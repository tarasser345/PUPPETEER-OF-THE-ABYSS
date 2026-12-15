using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    public enum RigAction
    {
        None,
        Dodge,
        Light,
        Heavy,
        Charge,
        Parry,
        Ranged,
        Hurt,
        Stagger,
        Dead
    }

    /// <summary>
    /// Кукла-марионетка, собранная из отдельных спрайтов (голова, торс, конечности).
    /// Анимация процедурная: позы считаются из скорости, состояния и фазы действия.
    /// Никаких AnimationClip и Animator — прототип не зависит от импортированных анимаций.
    /// </summary>
    public class PuppetRig : MonoBehaviour
    {
        // --- Пропорции (в юнитах, PPU = 256) ---
        const float HipsHeight = 0.98f;
        const float KneeDrop = 0.52f;
        const float AnkleDrop = 0.46f;
        const float ElbowDrop = 0.46f;
        const float HandDrop = 0.40f;
        const float ShoulderY = 0.64f;
        const float ShoulderX = 0.24f;
        const float NeckY = 0.74f;
        const float BodyHipHeight = 0.95f;
        const float BodyWorldHeight = 2.4f;

        // --- Что выставляет владелец (PlayerController / EnemyBase) ---
        public RigAction Action;
        public float ActionPhase;
        public float Speed01;
        public bool Grounded = true;
        public float VerticalSpeed;
        public bool WallSlide;
        public float WallDir;
        public float Facing = 1f;
        public bool Dead;
        public int SortingBase = Sorting.Player;
        public string CostumeId = PuppetCostume.Player;

        public Transform Pivot { get; private set; }
        public Transform HeadTransform { get; private set; }
        public bool BodyMode { get; private set; }
        public string CharacterId { get; private set; }

        Transform torso;
        Transform head;
        Transform scarf;
        Transform weapon;

        Transform shoulderL, elbowL, shoulderR, elbowR;
        Transform hipL, kneeL, hipR, kneeR;

        SpriteRenderer[] renderers;
        Color baseTint = Color.white;
        Color flashColor = Color.clear;
        float flashTimer;
        float runPhase;
        float idlePhase;
        float squash;
        float rollAngle;

        float curTorsoLean;
        float curHeadTilt;
        float curScarf;
        SpriteRenderer bodyRenderer;
        float bodyNorm = 1f;
        float curBodyTilt;
        float curBodyLunge;
        float curBodyBob;
        float curBodyRoll;
        Sprite bodySprite;
        Sprite poseIdle, poseRun1, poseRun2, poseJump, poseAttackWindup, poseAttackStrike, poseHit, poseDeath;
        bool hasBodyPoses;
        RigAction bodyPrevAction = RigAction.None;
        float bodyPrevPhase;
        bool bodyPrevValid;

        const int MaxAnimFrames = 24; // скан <clip>_00 .. <clip>_23, стоп на первом пропуске
        Sprite[] animIdle, animRun, animJump, animDash, animAttack, animHit, animDeath;
        bool hasBodyAnim;
        AnimClip animClip;
        float animTime;

        // ------------------------------------------------------------------ Phase 5A: масштаб кадров hero anim
        // P0 Gemini: масштаб поз героя скачет (hit 1586px vs idle 900px). Нормализуем каждый кадр по
        // landmark — площадь светлой маски-лица: k = sqrt(A(idle_00) / A(кадр)). 1.0 = idle-шкала.
        // Таблица посчитана offline (Tools/art_redesign/phase5_hero_scale.py); индексация = (int)AnimClip.
        // death НЕ нормализуем (1.0): там намеренное оседание/падение (398..863 px).
        static readonly float[][] HeroAnimScale =
        {
            null,                                                                  // None
            new float[] { 1.000f, 0.999f, 0.969f, 0.964f },                        // idle
            new float[] { 0.928f, 0.944f, 0.928f, 0.899f, 0.937f, 0.950f },        // run
            new float[] { 0.990f, 0.991f, 1.015f, 1.014f },                        // jump
            new float[] { 0.715f, 0.710f, 0.702f },                                // dash
            new float[] { 0.926f, 0.938f, 0.976f, 0.977f, 0.971f },                // attack
            new float[] { 0.593f, 0.519f },                                        // hit
            new float[] { 1.000f, 1.000f, 1.000f, 1.000f, 1.000f }                 // death (намеренно как есть)
        };

        // ------------------------------------------------------------------ Phase 5A: rim-light
        // 4 смещённых аддитивных дубля bodyRenderer позади него (золотистый контур по силуэту).
        // Создаются в body-режиме для всех персонажей (hero + enemies + bosses); частичный rig — без них.
        const float RimLightOffset = 0.045f; // в локальных юнитах Pivot (масштабируется root-scale и размером тела)
        static readonly Color RimLightColor = new Color(1.00f, 0.88f, 0.62f, 0.62f);
        SpriteRenderer[] rimRenderers;
        Vector3[] rimOffsets;

        /// <summary>Множитель масштаба текущего кадра anim (1 — bodyNorm/pose). Phase 5A.</summary>
        public float CurrentFrameScale { get; private set; }

        /// <summary>Есть ли у рига rim-light (только body-режим).</summary>
        public bool HasRimLight { get { return rimRenderers != null && rimRenderers.Length > 0; } }

        /// <summary>Есть ли у персонажа хотя бы один покадровый anim-клип (Batch 3).</summary>
        public bool HasBodyAnim { get { return hasBodyAnim; } }

        /// <summary>Играющий anim-клип (idle/run/jump/dash/attack/hit/death); "" — играет поза/body.</summary>
        public string CurrentClip { get; private set; }

        /// <summary>Индекс текущего кадра CurrentClip; -1 — кадр не из anim.</summary>
        public int CurrentFrame { get; private set; }

        /// <summary>Есть ли у персонажа хотя бы одна поза из characters/&lt;id&gt;/poses/ (Фаза 2).</summary>
        public bool HasBodyPoses { get { return hasBodyPoses; } }

        /// <summary>Логическая поза последнего кадра: idle/run1/run2/jump/attack_windup/attack_strike/hit/death/body; пусто, когда играет anim-клип.</summary>
        public string CurrentPose { get; private set; }

        public static PuppetRig Create(Transform parent, Vector3 localPos, Color tint, float scale, bool withWeapon,
            int sortingBase, string headSprite = "player/head", float headScale = 1f, bool withScarf = true,
            string weaponSprite = "player/blade", string costumeId = null, string characterId = null)
        {
            var go = new GameObject("PuppetRig");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = new Vector3(scale, scale, 1f);

            var rig = go.AddComponent<PuppetRig>();
            rig.SortingBase = sortingBase;
            rig.CostumeId = string.IsNullOrEmpty(costumeId) ? PuppetCostume.Player : costumeId;
            rig.CharacterId = characterId;
            rig.Build(withWeapon, headSprite, headScale, withScarf, weaponSprite);
            bool costumed = PuppetCostume.Exists(rig.CostumeId);
            if (rig.BodyMode || costumed)
            {
                rig.SetTint(Color.white);
            }
            else if (rig.CostumeId != PuppetCostume.Player)
            {
                Color accent = PuppetCostume.FallbackTint(rig.CostumeId);
                rig.SetTint(accent.a >= 1f && accent != Color.white ? accent : tint);
            }
            else
            {
                rig.SetTint(tint);
            }

            return rig;
        }

        void Build(bool withWeapon, string headSprite, float headScale, bool withScarf, string weaponSprite)
        {
            if (TryBuildBody())
            {
                return;
            }

            Pivot = Util.NewChild("Pivot", transform, new Vector3(0f, HipsHeight, 0f)).transform;

            // --- Ноги (позади торса) ---
            hipL = Part("HipL", Pivot, new Vector3(-0.12f, 0f, 0f), "leg_upper", P.Limb, SortingBase - 4);
            kneeL = Part("KneeL", hipL, new Vector3(0f, -KneeDrop, 0f), "leg_lower", P.Limb, SortingBase - 4);
            Part("AnkleL", kneeL, new Vector3(0f, -AnkleDrop, 0f), "foot", P.Foot, SortingBase - 3);

            hipR = Part("HipR", Pivot, new Vector3(0.12f, 0f, 0f), "leg_upper", P.Limb, SortingBase - 2);
            kneeR = Part("KneeR", hipR, new Vector3(0f, -KneeDrop, 0f), "leg_lower", P.Limb, SortingBase - 2);
            Part("AnkleR", kneeR, new Vector3(0f, -AnkleDrop, 0f), "foot", P.Foot, SortingBase - 1);

            // --- Торс ---
            torso = Part("Torso", Pivot, Vector3.zero, "torso", P.Torso, SortingBase);
            head = Part("Head", torso, new Vector3(0f, NeckY, 0f), headSprite, P.Head, SortingBase + 2);
            head.localScale = new Vector3(headScale, headScale, 1f);
            HeadTransform = head;
            if (withScarf)
            {
                if (!PuppetCostume.HasNoScarf(CostumeId))
                {
                    scarf = Part("Scarf", torso, new Vector3(0.02f, NeckY - 0.12f, 0f), "scarf", P.Scarf, SortingBase + 3);
                }
            }

            // --- Руки ---
            shoulderL = Part("ShoulderL", torso, new Vector3(-ShoulderX, ShoulderY, 0f), "arm_upper", P.Limb, SortingBase - 5);
            elbowL = Part("ElbowL", shoulderL, new Vector3(0f, -ElbowDrop, 0f), "arm_lower", P.Limb, SortingBase - 5);

            shoulderR = Part("ShoulderR", torso, new Vector3(ShoulderX, ShoulderY, 0f), "arm_upper", P.Limb, SortingBase + 4);
            elbowR = Part("ElbowR", shoulderR, new Vector3(0f, -ElbowDrop, 0f), "arm_lower", P.Limb, SortingBase + 4);

            if (withWeapon)
            {
                weapon = Part("Blade", elbowR, new Vector3(0f, -HandDrop, 0f), weaponSprite, P.Blade, SortingBase + 5);
                weapon.localRotation = Quaternion.Euler(0f, 0f, 118f);
            }

            CacheRenderers();
        }

        /// <summary>
        /// Цельная иллюстрация персонажа (characters/&lt;id&gt;/body): если файл есть, старый
        /// 11-частный риг не строится. Пивот внизу по центру; высота нормализуется к 2.4 юнита
        /// (масштаб баланса применяется корнем, как и у старого рига).
        /// </summary>
        bool TryBuildBody()
        {
            if (string.IsNullOrEmpty(CharacterId))
            {
                return false;
            }

            Sprite body = Art.Get("characters/" + CharacterId + "/body", P.BodyFoot);
            if (body == Art.Missing)
            {
                return false;
            }

            BodyMode = true;
            Pivot = Util.NewChild("Pivot", transform, new Vector3(0f, BodyHipHeight, 0f)).transform;
            bodyRenderer = Util.NewRenderer("Body", Pivot, SortingBase);
            bodyRenderer.sprite = body;
            bodyRenderer.sortingOrder = SortingBase;
            bodyRenderer.transform.localPosition = new Vector3(0f, -BodyHipHeight, 0f);
            bodyNorm = BodyHeightFor(CharacterId) / Mathf.Max(0.01f, body.bounds.size.y);
            bodyRenderer.transform.localScale = new Vector3(bodyNorm, bodyNorm, 1f);
            bodySprite = body;
            CurrentPose = "body";
            CurrentClip = "";
            CurrentFrame = -1;
            LoadBodyPoses();
            LoadBodyAnimations();
            CurrentFrameScale = 1f;
            BuildRimLight();
            HeadTransform = Util.NewChild("HeadAnchor", Pivot, new Vector3(0f, 1.2f, 0f)).transform;
            CacheRenderers();
            return true;
        }

        /// <summary>Целевая высота тела в юнитах (до множителя scale из баланса): боссы заметно крупнее героя.</summary>
        static float BodyHeightFor(string id)
        {
            switch (id)
            {
                case "boss_usher": return 3.05f;
                case "boss_richter": return 3.75f;
                case "boss_bonnie": return 3.45f;
                case "boss_shadow": return 2.85f;
                case "boss_puppeteer": return 3.45f;
                case "boss_black": return 3.45f;
                case "boss_director": return 4.30f;
                case "warden": return 2.55f;
                case "executioner": return 2.55f;
                case "strongman": return 2.65f;
                case "porter": return 2.50f;
                case "guard": return 2.45f;
                case "judge": return 2.55f;
                default: return BodyWorldHeight;
            }
        }

        // ------------------------------------------------------------------ Фаза 2: позы

        /// <summary>Логические позы body-режима (файлы characters/&lt;id&gt;/poses/&lt;key&gt;.png).</summary>
        enum BodyPose
        {
            None,
            Idle,
            Run1,
            Run2,
            Jump,
            AttackWindup,
            AttackStrike,
            Hit,
            Death
        }

        /// <summary>
        /// Загружает доступные позы персонажа. Отсутствующие файлы Art.Get вернёт как Art.Missing —
        /// превращаем их в null и молча пропускаем: если поз нет вовсе, остаётся строго body.png.
        /// </summary>
        void LoadBodyPoses()
        {
            string prefix = "characters/" + CharacterId + "/poses/";
            poseIdle = PoseOrNull(prefix + "idle");
            poseRun1 = PoseOrNull(prefix + "run1");
            poseRun2 = PoseOrNull(prefix + "run2");
            poseJump = PoseOrNull(prefix + "jump");
            poseAttackWindup = PoseOrNull(prefix + "attack_windup");
            poseAttackStrike = PoseOrNull(prefix + "attack_strike");
            poseHit = PoseOrNull(prefix + "hit");
            poseDeath = PoseOrNull(prefix + "death");
            hasBodyPoses = poseIdle != null || poseRun1 != null || poseRun2 != null || poseJump != null
                || poseAttackWindup != null || poseAttackStrike != null || poseHit != null || poseDeath != null;
        }

        static Sprite PoseOrNull(string path)
        {
            Sprite s = Art.Get(path, P.BodyFoot);
            return s == Art.Missing ? null : s;
        }

        /// <summary>
        /// Выбор логической позы по состоянию и фазе действия. Тайминги согласованы с AnimateBody
        /// и с тем, как PlayerController / PuppetEnemy / BossPuppet заполняют Action и ActionPhase.
        /// </summary>
        BodyPose SelectBodyPose(float p, bool sameAction, float prevPhase)
        {
            if (Dead)
            {
                return BodyPose.Death;
            }

            switch (Action)
            {
                case RigAction.Dodge:
                    // Кувырок остаётся процедурным (вращение Pivot вокруг бёдер); под ним — idle-поза.
                    return BodyPose.Idle;
                case RigAction.Charge:
                    // У врагов замах приходит как Charge с растущей фазой.
                    return BodyPose.AttackWindup;
                case RigAction.Light:
                    // Игрок: ActionPhase = attackTime / Total. Активный кадр начинается ~0.19–0.24
                    // и заканчивается ~0.46–0.49; затем recovery → idle.
                    if (p < 0.21f) return BodyPose.AttackWindup;
                    if (p < 0.49f) return BodyPose.AttackStrike;
                    return BodyPose.Idle;
                case RigAction.Heavy:
                    return SelectHeavyPose(p, sameAction, prevPhase);
                case RigAction.Parry:
                    if (p < 0.30f) return BodyPose.AttackWindup;
                    if (p < 0.70f) return BodyPose.AttackStrike;
                    return BodyPose.Idle;
                case RigAction.Ranged:
                    if (p < 0.45f) return BodyPose.AttackWindup;
                    if (p < 0.82f) return BodyPose.AttackStrike;
                    return BodyPose.Idle;
                case RigAction.Hurt:
                case RigAction.Stagger:
                    return BodyPose.Hit;
                case RigAction.Dead:
                    return BodyPose.Death;
            }

            if (WallSlide) return BodyPose.Jump;      // в воздухе у стены — прыжковая поза
            if (!Grounded) return BodyPose.Jump;
            if (Speed01 > 0.06f)
            {
                // Два беговых кадра: переключаем на каждой полуволне runPhase (контакт/перенос ноги).
                return Mathf.Sin(runPhase) >= 0f ? BodyPose.Run1 : BodyPose.Run2;
            }

            return BodyPose.Idle;
        }

        /// <summary>
        /// Heavy — многозначное действие: у игрока это DownAttack (ActionPhase всегда 0.5),
        /// у врагов Strike (0.15) и Recover (0.75) — фиксированные метки, у босса Windup растёт 0→1,
        /// а Strike равен 1. Поэтому различаем растущую фазу (замах) и статичную метку (удар/восстановление).
        /// </summary>
        BodyPose SelectHeavyPose(float p, bool sameAction, float prevPhase)
        {
            if (p >= 0.995f)
            {
                return BodyPose.AttackStrike; // босс: Strike (ActionPhase == 1)
            }

            float delta = p - prevPhase;
            bool rising = sameAction && delta > 0f && delta < 0.45f;
            if (rising)
            {
                return BodyPose.AttackWindup; // босс: замах, фаза растёт 0→1
            }

            if (!sameAction && bodyPrevAction != RigAction.Charge && p < 0.45f)
            {
                return BodyPose.AttackWindup; // первый кадр замаха босса (фаза ещё малая)
            }

            if (p >= 0.66f)
            {
                return BodyPose.Idle; // враг: Recover (0.75) — удар уже позади
            }

            return BodyPose.AttackStrike; // враг: Strike (0.15); игрок: DownAttack (0.5)
        }

        /// <summary>Спрайт логической позы с безопасной цепочкой fallback (null — остаётся body.png).</summary>
        Sprite PoseFor(BodyPose pose)
        {
            switch (pose)
            {
                case BodyPose.Idle:
                    return poseIdle;
                case BodyPose.Run1:
                    return poseRun1 != null ? poseRun1 : poseIdle;
                case BodyPose.Run2:
                    return poseRun2 != null ? poseRun2 : (poseRun1 != null ? poseRun1 : poseIdle);
                case BodyPose.Jump:
                    return poseJump != null ? poseJump : poseIdle;
                case BodyPose.AttackWindup:
                    return poseAttackWindup != null ? poseAttackWindup : poseIdle;
                case BodyPose.AttackStrike:
                    return poseAttackStrike != null ? poseAttackStrike
                        : (poseAttackWindup != null ? poseAttackWindup : poseIdle);
                case BodyPose.Hit:
                    return poseHit != null ? poseHit : poseIdle;
                case BodyPose.Death:
                    return poseDeath != null ? poseDeath : (poseHit != null ? poseHit : poseIdle);
                default:
                    return poseIdle;
            }
        }

        static string PoseKey(BodyPose pose)
        {
            switch (pose)
            {
                case BodyPose.Idle: return "idle";
                case BodyPose.Run1: return "run1";
                case BodyPose.Run2: return "run2";
                case BodyPose.Jump: return "jump";
                case BodyPose.AttackWindup: return "attack_windup";
                case BodyPose.AttackStrike: return "attack_strike";
                case BodyPose.Hit: return "hit";
                case BodyPose.Death: return "death";
                default: return "body";
            }
        }

        // ------------------------------------------------------------------ Batch 3: покадровые анимации

        /// <summary>Клипы покадровых анимаций: characters/&lt;id&gt;/anim/&lt;clip&gt;_&lt;NN&gt;.png.</summary>
        enum AnimClip
        {
            None,
            Idle,
            Run,
            Jump,
            Dash,
            Attack,
            Hit,
            Death
        }

        /// <summary>Грузит доступные anim-клипы персонажа; отсутствующие остаются null (без ошибок).</summary>
        void LoadBodyAnimations()
        {
            string prefix = "characters/" + CharacterId + "/anim/";
            animIdle = LoadAnimClip(prefix + "idle");
            animRun = LoadAnimClip(prefix + "run");
            animJump = LoadAnimClip(prefix + "jump");
            animDash = LoadAnimClip(prefix + "dash");
            animAttack = LoadAnimClip(prefix + "attack");
            animHit = LoadAnimClip(prefix + "hit");
            animDeath = LoadAnimClip(prefix + "death");
            hasBodyAnim = animIdle != null || animRun != null || animJump != null || animDash != null
                || animAttack != null || animHit != null || animDeath != null;
        }

        /// <summary>Читает подряд идущие кадры &lt;prefix&gt;00, &lt;prefix&gt;01, ... до первого отсутствующего.</summary>
        static Sprite[] LoadAnimClip(string prefix)
        {
            List<Sprite> frames = null;
            for (int i = 0; i < MaxAnimFrames; i++)
            {
                Sprite s = Art.Get(prefix + i.ToString("00"), P.BodyFoot);
                if (s == Art.Missing)
                {
                    break;
                }

                if (frames == null)
                {
                    frames = new List<Sprite>();
                }

                frames.Add(s);
            }

            return frames != null ? frames.ToArray() : null;
        }

        Sprite[] ClipFrames(AnimClip clip)
        {
            switch (clip)
            {
                case AnimClip.Idle: return animIdle;
                case AnimClip.Run: return animRun;
                case AnimClip.Jump: return animJump;
                case AnimClip.Dash: return animDash;
                case AnimClip.Attack: return animAttack;
                case AnimClip.Hit: return animHit;
                case AnimClip.Death: return animDeath;
                default: return null;
            }
        }

        static string ClipKey(AnimClip clip)
        {
            switch (clip)
            {
                case AnimClip.Idle: return "idle";
                case AnimClip.Run: return "run";
                case AnimClip.Jump: return "jump";
                case AnimClip.Dash: return "dash";
                case AnimClip.Attack: return "attack";
                case AnimClip.Hit: return "hit";
                case AnimClip.Death: return "death";
                default: return "";
            }
        }

        /// <summary>FPS таймерных клипов (12–15); attack синхронизируется по ActionPhase, а не по таймеру.</summary>
        static float ClipFps(AnimClip clip)
        {
            switch (clip)
            {
                case AnimClip.Idle: return 12f;
                case AnimClip.Run: return 12f;
                case AnimClip.Jump: return 12f;
                case AnimClip.Dash: return 15f;
                case AnimClip.Hit: return 12f;
                case AnimClip.Death: return 12f;
                default: return 12f;
            }
        }

        /// <summary>Какой anim-клип соответствует состоянию (те же правила, что у поз, но Dodge→dash, Charge→attack).</summary>
        AnimClip SelectBodyClip()
        {
            if (Dead)
            {
                return AnimClip.Death;
            }

            switch (Action)
            {
                case RigAction.Dodge:
                    return AnimClip.Dash;
                case RigAction.Charge:
                case RigAction.Light:
                case RigAction.Heavy:
                case RigAction.Parry:
                case RigAction.Ranged:
                    return AnimClip.Attack;
                case RigAction.Hurt:
                case RigAction.Stagger:
                    return AnimClip.Hit;
                case RigAction.Dead:
                    return AnimClip.Death;
            }

            if (WallSlide) return AnimClip.Jump;
            if (!Grounded) return AnimClip.Jump;
            if (Speed01 > 0.06f) return AnimClip.Run;
            return AnimClip.Idle;
        }

        /// <summary>
        /// Прогресс клипа attack (0..1) по фазе действия. 5-кадровый контракт: 00–01 замах,
        /// 02 — удар (активный кадр), 03 — проводка, 04 — возврат. Тот же разбор Heavy, что и у поз.
        /// </summary>
        float AttackStage(float p, RigAction action, bool sameAction, float prevPhase)
        {
            switch (action)
            {
                case RigAction.Light:
                    // GameBalance: активный кадр ~0.19–0.24 .. 0.46–0.49 от Total.
                    if (p < 0.21f) return 0.40f * (p / 0.21f);
                    if (p < 0.47f) return 0.40f + 0.20f * ((p - 0.21f) / 0.26f);
                    if (p < 0.68f) return 0.60f + 0.20f * ((p - 0.47f) / 0.21f);
                    return 0.80f + 0.20f * Mathf.Clamp01((p - 0.68f) / 0.32f);
                case RigAction.Ranged:
                    // Выстрел на p = 0.55 (rangedTimer >= rangedCastTime * 0.55).
                    if (p < 0.42f) return 0.40f * (p / 0.42f);
                    if (p < 0.68f) return 0.40f + 0.20f * ((p - 0.42f) / 0.26f);
                    if (p < 0.88f) return 0.60f + 0.20f * ((p - 0.68f) / 0.20f);
                    return 0.80f + 0.20f * Mathf.Clamp01((p - 0.88f) / 0.12f);
                case RigAction.Parry:
                    // Парри-окно 0.02–0.21 c из 0.44 c → p 0.045–0.477: кадр 02 держим в окне.
                    if (p < 0.05f) return 0.20f * (p / 0.05f);
                    if (p < 0.20f) return 0.20f + 0.20f * ((p - 0.05f) / 0.15f);
                    if (p < 0.50f) return 0.40f + 0.20f * ((p - 0.20f) / 0.30f);
                    if (p < 0.72f) return 0.60f + 0.20f * ((p - 0.50f) / 0.22f);
                    return 0.80f + 0.20f * Mathf.Clamp01((p - 0.72f) / 0.28f);
                case RigAction.Charge:
                    return 0.38f * p; // замах: только кадры 00–01
                case RigAction.Heavy:
                {
                    if (p >= 0.995f) return 0.50f; // босс: Strike (ActionPhase == 1)
                    float delta = p - prevPhase;
                    if (sameAction && delta > 0f && delta < 0.45f) return 0.38f * p; // босс: Windup (0→1)
                    if (!sameAction && bodyPrevAction != RigAction.Charge && p < 0.45f) return 0.38f * p;
                    if (p >= 0.66f) return 0.90f; // враг: Recover (0.75)
                    return 0.50f;                 // враг: Strike (0.15); игрок: DownAttack (0.5)
                }
                default:
                    return 0.50f;
            }
        }

        int AttackFrameIndex(int count, float p, RigAction action, bool sameAction, float prevPhase)
        {
            float stage = Mathf.Clamp01(AttackStage(p, action, sameAction, prevPhase));
            int idx = Mathf.FloorToInt(stage * count);
            if (idx < 0) idx = 0;
            if (idx >= count) idx = count - 1;
            return idx;
        }

        // ------------------------------------------------------------------ Phase 5A: helpers

        /// <summary>
        /// Коэффициент нормализации масштаба конкретного кадра hero anim (Phase 5A, таблица HeroAnimScale).
        /// 1 — без изменений (idle-шкала, death, позы/body, другие персонажи).
        /// </summary>
        float AnimFrameScale(AnimClip clip, int frame)
        {
            if (CharacterId != "player" || clip == AnimClip.None || clip == AnimClip.Death)
            {
                return 1f;
            }

            int ci = (int)clip;
            if (ci < 0 || ci >= HeroAnimScale.Length)
            {
                return 1f;
            }

            float[] arr = HeroAnimScale[ci];
            if (arr == null || frame < 0 || frame >= arr.Length)
            {
                return 1f;
            }

            return arr[frame];
        }

        /// <summary>Создаёт 4 аддитивных дубля bodyRenderer позади него (только body-режим).</summary>
        void BuildRimLight()
        {
            Material additive = Art.AdditiveMaterial();
            float k = BodyHeightFor(CharacterId) / BodyWorldHeight; // пропорционально росту тела (боссы крупнее)
            float dx = RimLightOffset * k;
            float dy = RimLightOffset * k;
            rimOffsets = new Vector3[]
            {
                new Vector3(-dx, dy, 0f),
                new Vector3(dx, dy, 0f),
                new Vector3(-dx, -dy, 0f),
                new Vector3(dx, -dy, 0f)
            };

            rimRenderers = new SpriteRenderer[rimOffsets.Length];
            for (int i = 0; i < rimRenderers.Length; i++)
            {
                SpriteRenderer r = Util.NewRenderer("RimLight" + i, Pivot, SortingBase - 1);
                r.sprite = bodyRenderer.sprite;
                if (additive != null)
                {
                    r.sharedMaterial = additive;
                }

                r.color = RimLightColor;
                r.transform.localPosition = bodyRenderer.transform.localPosition + rimOffsets[i];
                r.transform.localScale = bodyRenderer.transform.localScale;
                rimRenderers[i] = r;
            }
        }

        /// <summary>
        /// Синхронизирует rim-light с текущим кадром/масштабом/позицией bodyRenderer и его альфой
        /// (FadeOut врагов/боссов меняет alpha body-рендерера — контур гаснет вместе с телом).
        /// </summary>
        void SyncRimLight()
        {
            if (rimRenderers == null)
            {
                return;
            }

            float alpha = bodyRenderer.color.a;
            for (int i = 0; i < rimRenderers.Length; i++)
            {
                SpriteRenderer r = rimRenderers[i];
                if (r == null)
                {
                    continue;
                }

                r.sprite = bodyRenderer.sprite;
                r.transform.localScale = bodyRenderer.transform.localScale;
                r.transform.localPosition = bodyRenderer.transform.localPosition + rimOffsets[i];
                Color c = RimLightColor;
                c.a *= alpha;
                r.color = c;
            }
        }

        Transform Part(string name, Transform parent, Vector3 localPos, string part, Vector2 pivot, int order)
        {
            var sr = Util.NewRenderer(name, parent, order);
            sr.transform.localPosition = localPos;
            sr.sprite = ResolvePart(part, pivot);
            return sr.transform;
        }

        /// <summary>
        /// Спрайт части: полные пути (голова/оружие вида "heads/head_usher") используются как есть,
        /// «короткие» части тела (torso/arm_*) сначала ищутся в костюме, затем в player/.
        /// </summary>
        Sprite ResolvePart(string part, Vector2 pivot)
        {
            if (!string.IsNullOrEmpty(part) && part.IndexOf('/') >= 0)
            {
                Sprite direct = Art.Get(part, pivot);
                if (direct != Art.Missing)
                {
                    return direct;
                }

                int slash = part.LastIndexOf('/');
                string leaf = slash >= 0 ? part.Substring(slash + 1) : part;
                return Art.Get("player/" + leaf, pivot);
            }

            if (PuppetCostume.Exists(CostumeId))
            {
                Sprite costume = Art.Get(PuppetCostume.PartPath(CostumeId, part), pivot);
                if (costume != Art.Missing)
                {
                    return costume;
                }
            }

            return Art.Get("player/" + part, pivot);
        }

        void CacheRenderers()
        {
            SpriteRenderer[] all = GetComponentsInChildren<SpriteRenderer>(true);
            if (rimRenderers == null || rimRenderers.Length == 0)
            {
                renderers = all;
                return;
            }

            // rim-light дубли не входят в renderers: SetTint/Flash/ApplyColors их не перекрашивают
            // (они всегда золотистые; альфу им выставляет SyncRimLight по bodyRenderer.color.a).
            var kept = new List<SpriteRenderer>(all.Length);
            for (int i = 0; i < all.Length; i++)
            {
                bool isRim = false;
                for (int j = 0; j < rimRenderers.Length; j++)
                {
                    if (rimRenderers[j] == all[i])
                    {
                        isRim = true;
                        break;
                    }
                }

                if (!isRim)
                {
                    kept.Add(all[i]);
                }
            }

            renderers = kept.ToArray();
        }

        public void SetTint(Color tint)
        {
            baseTint = tint;
            ApplyColors();
        }

        public void Flash(Color color, float duration)
        {
            flashColor = color;
            flashTimer = Mathf.Max(flashTimer, duration);
            ApplyColors();
        }

        public void Squash(float amount)
        {
            squash = Mathf.Max(squash, amount);
        }

        void ApplyColors()
        {
            if (renderers == null)
            {
                return;
            }

            Color c = flashTimer > 0f ? flashColor : baseTint;
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                {
                    renderers[i].color = c;
                }
            }
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)
            {
                return;
            }

            if (renderers == null)
            {
                CacheRenderers();
            }

            if (BodyMode)
            {
                AnimateBody(dt);
            }
            else
            {
                Animate(dt);
            }

            if (flashTimer > 0f)
            {
                flashTimer -= dt;
                if (flashTimer < 0f)
                {
                    flashTimer = 0f;
                }

                ApplyColors();
            }
        }

        void Animate(float dt)
        {
            float targetTorsoLean = 0f;
            float targetHeadTilt = 0f;
            float targetScarf = 0f;

            float hipLTarget = 0f, kneeLTarget = 0f;
            float hipRTarget = 0f, kneeRTarget = 0f;
            float shoulderLTarget = 0f, elbowLTarget = 0f;
            float shoulderRTarget = 0f, elbowRTarget = 0f;
            float weaponTarget = 118f;
            float bodyBob = 0f;

            if (Action == RigAction.None)
            {
                idlePhase += dt;
            }

            float idleSway = Mathf.Sin(idlePhase * 1.7f) * 3f;

            if (Dead)
            {
                hipLTarget = 12f;
                hipRTarget = -8f;
                kneeLTarget = -18f;
                kneeRTarget = -10f;
                shoulderLTarget = -28f;
                elbowLTarget = 20f;
                shoulderRTarget = 30f;
                elbowRTarget = 15f;
                targetTorsoLean = -58f;
                targetHeadTilt = -30f;
                weaponTarget = 60f;
            }
            else if (Action == RigAction.Dodge)
            {
                float p = Mathf.Clamp01(ActionPhase);
                rollAngle = 360f * p;
                hipLTarget = 55f;
                hipRTarget = 35f;
                kneeLTarget = -95f;
                kneeRTarget = -80f;
                shoulderLTarget = 60f;
                elbowLTarget = -40f;
                shoulderRTarget = 30f;
                elbowRTarget = -70f;
                targetTorsoLean = -18f;
                targetHeadTilt = 22f;
                weaponTarget = 200f;
            }
            else if (Action == RigAction.Hurt)
            {
                float p = Mathf.Clamp01(ActionPhase);
                targetTorsoLean = -26f * (1f - p) - 6f;
                targetHeadTilt = -20f * (1f - p);
                shoulderLTarget = 42f;
                elbowLTarget = -25f;
                shoulderRTarget = 55f;
                elbowRTarget = -20f;
                hipLTarget = -18f;
                hipRTarget = 12f;
                kneeLTarget = -22f;
                kneeRTarget = -14f;
                weaponTarget = 130f;
            }
            else if (Action == RigAction.Stagger)
            {
                targetTorsoLean = 8f + Mathf.Sin(ActionPhase * 18f) * 7f;
                targetHeadTilt = 14f;
                shoulderLTarget = -20f;
                elbowLTarget = -15f;
                shoulderRTarget = -30f;
                elbowRTarget = -10f;
                hipLTarget = -8f;
                hipRTarget = 6f;
                kneeLTarget = -14f;
                kneeRTarget = -10f;
                weaponTarget = 150f;
            }
            else if (Action == RigAction.Parry)
            {
                float p = Mathf.Clamp01(ActionPhase);
                float strike = Mathf.Clamp01(p * 3.2f);
                shoulderRTarget = Mathf.Lerp(-70f, 42f, strike);
                elbowRTarget = Mathf.Lerp(-95f, 12f, strike);
                weaponTarget = Mathf.Lerp(150f, 30f, strike);
                shoulderLTarget = -20f;
                elbowLTarget = -35f;
                targetTorsoLean = -8f;
                targetHeadTilt = -4f;
                hipLTarget = -6f;
                hipRTarget = 10f;
                kneeLTarget = -10f;
                kneeRTarget = -6f;
            }
            else if (Action == RigAction.Ranged)
            {
                // Выстрел из-под плаща свободной (левой) рукой: катана остаётся опущена.
                float p = Mathf.Clamp01(ActionPhase);
                float raise = Mathf.Clamp01(p * 3.6f);
                shoulderLTarget = Mathf.Lerp(-38f, 96f, raise);
                elbowLTarget = Mathf.Lerp(-52f, -8f, raise);
                shoulderRTarget = -12f;
                elbowRTarget = -26f;
                weaponTarget = 122f;
                targetTorsoLean = -3f - raise * 7f;
                targetHeadTilt = -5f * raise;
                hipLTarget = -8f;
                hipRTarget = 6f;
                kneeLTarget = -10f;
                kneeRTarget = -6f;
                targetScarf = 16f;
            }
            else if (Action == RigAction.Light)
            {
                float p = Mathf.Clamp01(ActionPhase);
                float windup = Mathf.Clamp01(p / 0.35f);
                float swing = Mathf.Clamp01((p - 0.3f) / 0.25f);
                float recover = Mathf.Clamp01((p - 0.6f) / 0.4f);

                float shoulder = Mathf.Lerp(-35f, -115f, windup);
                float elbow = Mathf.Lerp(-10f, -55f, windup);
                shoulder = Mathf.Lerp(shoulder, 75f, swing);
                elbow = Mathf.Lerp(elbow, 5f, swing);
                shoulder = Mathf.Lerp(shoulder, -10f, recover);
                elbow = Mathf.Lerp(elbow, -20f, recover);

                shoulderRTarget = shoulder;
                elbowRTarget = elbow;
                weaponTarget = Mathf.Lerp(118f, Mathf.Lerp(118f, 20f, windup), swing);
                shoulderLTarget = -25f + swing * 30f;
                elbowLTarget = -30f;
                targetTorsoLean = -6f - swing * 14f;
                targetHeadTilt = -4f;
                hipLTarget = -10f + swing * 16f;
                hipRTarget = 10f - swing * 10f;
                kneeLTarget = -12f;
                kneeRTarget = -8f;
            }
            else if (Action == RigAction.Charge)
            {
                float charge = Mathf.Clamp01(ActionPhase);
                shoulderRTarget = Mathf.Lerp(-20f, -150f, charge);
                elbowRTarget = Mathf.Lerp(-10f, -80f, charge);
                weaponTarget = Mathf.Lerp(118f, 190f, charge);
                shoulderLTarget = -45f * charge - 15f;
                elbowLTarget = -50f * charge;
                targetTorsoLean = 16f * charge;
                targetHeadTilt = 10f * charge;
                hipLTarget = 12f * charge;
                hipRTarget = -12f * charge;
                kneeLTarget = -22f * charge - 6f;
                kneeRTarget = -18f * charge - 4f;
                bodyBob = -0.06f * charge;
            }
            else if (Action == RigAction.Heavy)
            {
                float p = Mathf.Clamp01(ActionPhase);
                float swing = Mathf.Clamp01(p / 0.3f);
                float recover = Mathf.Clamp01((p - 0.5f) / 0.5f);

                float shoulder = Mathf.Lerp(-150f, 95f, swing);
                float elbow = Mathf.Lerp(-80f, 10f, swing);
                shoulderRTarget = Mathf.Lerp(shoulder, -15f, recover);
                elbowRTarget = Mathf.Lerp(elbow, -25f, recover);
                weaponTarget = Mathf.Lerp(190f, 25f, swing);
                shoulderLTarget = -50f + swing * 70f;
                elbowLTarget = -55f;
                targetTorsoLean = 18f - swing * 34f;
                targetHeadTilt = 8f - swing * 12f;
                hipLTarget = 16f - swing * 30f;
                hipRTarget = -14f + swing * 22f;
                kneeLTarget = -26f + swing * 18f;
                kneeRTarget = -20f + swing * 14f;
            }
            else if (WallSlide)
            {
                targetTorsoLean = -WallDir * 10f;
                targetHeadTilt = WallDir * 8f;
                shoulderLTarget = WallDir * 60f;
                elbowLTarget = -70f;
                shoulderRTarget = -WallDir * 25f;
                elbowRTarget = -20f;
                hipLTarget = WallDir * 22f;
                kneeLTarget = -40f;
                hipRTarget = WallDir * 6f;
                kneeRTarget = -12f;
                weaponTarget = 128f;
            }
            else if (!Grounded)
            {
                float rising = Mathf.Clamp(VerticalSpeed * 0.05f, -1f, 1f);
                hipLTarget = 26f + rising * 12f;
                kneeLTarget = -55f;
                hipRTarget = -12f;
                kneeRTarget = -24f;
                shoulderLTarget = -55f - rising * 20f;
                elbowLTarget = -30f;
                shoulderRTarget = 25f;
                elbowRTarget = -35f;
                weaponTarget = 140f;
                targetTorsoLean = -4f + rising * 6f;
                targetHeadTilt = 4f;
                targetScarf = 35f;
            }
            else if (Speed01 > 0.06f)
            {
                runPhase += dt * (7f + 9f * Speed01);
                float s = Mathf.Sin(runPhase);
                float c = Mathf.Cos(runPhase);

                hipLTarget = s * (34f * Speed01 + 8f);
                hipRTarget = -s * (34f * Speed01 + 8f);
                kneeLTarget = -Mathf.Max(0f, -c) * (55f * Speed01) - 8f;
                kneeRTarget = -Mathf.Max(0f, c) * (55f * Speed01) - 8f;

                shoulderLTarget = -s * (26f * Speed01) - 8f;
                elbowLTarget = -28f - Speed01 * 18f;
                shoulderRTarget = s * (22f * Speed01) - 12f;
                elbowRTarget = -34f;

                targetTorsoLean = -(6f + 8f * Speed01);
                targetHeadTilt = 3f + Mathf.Sin(runPhase * 2f) * 2f;
                targetScarf = 45f * Speed01;
                bodyBob = Mathf.Abs(c) * 0.045f * Speed01 - 0.015f;
                weaponTarget = 118f + Mathf.Sin(runPhase) * 10f;
            }
            else
            {
                float breath = Mathf.Sin(idlePhase * 1.25f);
                targetTorsoLean = breath * 1.6f;
                targetHeadTilt = -breath * 2.2f + 2f;
                shoulderLTarget = idleSway - 4f;
                elbowLTarget = -16f + breath * 2f;
                shoulderRTarget = -idleSway - 6f;
                elbowRTarget = -18f;
                hipLTarget = 2f;
                hipRTarget = -2f;
                kneeLTarget = -4f;
                kneeRTarget = -3f;
                bodyBob = breath * 0.012f;
                targetScarf = 6f + breath * 3f;
            }

            if (Action != RigAction.Dodge)
            {
                rollAngle = Mathf.MoveTowards(rollAngle, 360f * Mathf.Round(rollAngle / 360f), dt * 720f);
            }

            float k = (Action == RigAction.Light || Action == RigAction.Heavy || Action == RigAction.Parry) ? 26f : 14f;
            float blend = 1f - Mathf.Exp(-k * dt);

            curTorsoLean = Mathf.Lerp(curTorsoLean, targetTorsoLean, blend);
            curHeadTilt = Mathf.Lerp(curHeadTilt, targetHeadTilt, blend);
            curScarf = Mathf.Lerp(curScarf, targetScarf, blend);

            hipL.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(hipL.localEulerAngles.z, hipLTarget, blend));
            hipR.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(hipR.localEulerAngles.z, hipRTarget, blend));
            kneeL.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(kneeL.localEulerAngles.z, kneeLTarget, blend));
            kneeR.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(kneeR.localEulerAngles.z, kneeRTarget, blend));

            shoulderL.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(shoulderL.localEulerAngles.z, shoulderLTarget, blend));
            elbowL.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(elbowL.localEulerAngles.z, elbowLTarget, blend));
            shoulderR.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(shoulderR.localEulerAngles.z, shoulderRTarget, blend));
            elbowR.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(elbowR.localEulerAngles.z, elbowRTarget, blend));

            if (weapon != null)
            {
                weapon.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpAngle(weapon.localEulerAngles.z, weaponTarget, blend));
            }

            torso.localRotation = Quaternion.Euler(0f, 0f, curTorsoLean);
            head.localRotation = Quaternion.Euler(0f, 0f, curHeadTilt);
            if (scarf != null)
            {
                scarf.localRotation = Quaternion.Euler(0f, 0f, -curScarf);
            }

            squash = Mathf.MoveTowards(squash, 0f, dt * 4f);
            float bob = bodyBob - squash * 0.18f;
            Pivot.localPosition = new Vector3(0f, HipsHeight + bob, 0f);
            Pivot.localScale = new Vector3(1f + squash * 0.35f, 1f - squash * 0.35f, 1f);

            float sign = Facing >= 0f ? 1f : -1f;
            Vector3 sc = transform.localScale;
            float magnitude = Mathf.Abs(sc.x);
            transform.localScale = new Vector3(magnitude * sign, sc.y, sc.z);

            Pivot.localRotation = Quaternion.Euler(0f, 0f, rollAngle * Facing);
        }

        /// <summary>
        /// Процедурная анимация цельного body-спрайта: наклон/выпад/покачивание/кувырок.
        /// Боевая логика, тайминги и хитбоксы по-прежнему живут в контроллерах и не зависят от рига.
        /// </summary>
        void AnimateBody(float dt)
        {
            float p = Mathf.Clamp01(ActionPhase);
            bool sameAction = bodyPrevValid && Action == bodyPrevAction;
            float prevBodyPhase = bodyPrevPhase;
            float targetTilt = 0f;
            float targetLunge = 0f;
            float targetBob = 0f;
            float targetRoll = 0f;
            float k = 14f;
            float frameScale = 1f;
            CurrentFrameScale = 1f;

            if (Action == RigAction.None)
            {
                idlePhase += dt;
            }

            if (Dead)
            {
                // Финальная смерть уже нарисована (death-поза или death-анимация): старый
                // процедурный завал вокруг бёдер отключаем, иначе арт уходит под пол.
                bool hasDeathArt = poseDeath != null || (animDeath != null && animDeath.Length > 0);
                if (hasDeathArt)
                {
                    targetTilt = 0f;
                    targetLunge = 0f;
                    targetBob = 0f;
                    k = 18f;
                }
                else
                {
                    targetTilt = 78f;
                    targetLunge = -0.08f;
                    targetBob = -0.52f;
                    k = 10f;
                }
            }
            else if (Action == RigAction.Dodge)
            {
                // Если есть dash-клип — кадры сами показывают уклонение, процедурный кувырок
                // не накладываем. Без dash-клипа — прежний roll (pose idle + кувырок).
                if (animDash == null)
                {
                    targetRoll = 360f * p * Facing;
                    targetBob = 0.05f * Mathf.Sin(Mathf.PI * p);
                }
                k = 24f;
            }
            else if (Action == RigAction.Hurt)
            {
                float q = 1f - p;
                targetTilt = 18f * q + 3f;
                targetLunge = -0.12f * q;
                k = 18f;
            }
            else if (Action == RigAction.Stagger)
            {
                targetTilt = Mathf.Sin(p * 18f) * 7f;
                targetLunge = Mathf.Sin(p * 12f) * 0.045f;
                k = 18f;
            }
            else if (Action == RigAction.Parry)
            {
                float strike = Mathf.Clamp01(p * 3.2f);
                targetTilt = Mathf.Lerp(6f, -8f, strike);
                targetLunge = Mathf.Lerp(-0.05f, 0.09f, strike);
                k = 26f;
            }
            else if (Action == RigAction.Ranged)
            {
                float raise = Mathf.Clamp01(p * 3.6f);
                targetTilt = 6f * raise;
                targetLunge = -0.06f * raise;
                k = 20f;
            }
            else if (Action == RigAction.Light)
            {
                float windup = Mathf.Clamp01(p / 0.35f);
                float swing = Mathf.Clamp01((p - 0.30f) / 0.25f);
                float recover = Mathf.Clamp01((p - 0.60f) / 0.40f);
                float tilt = Mathf.Lerp(8f * windup, -18f, swing);
                float lunge = Mathf.Lerp(-0.05f * windup, 0.16f, swing);
                targetTilt = Mathf.Lerp(tilt, 0f, recover);
                targetLunge = Mathf.Lerp(lunge, 0f, recover);
                k = 26f;
            }
            else if (Action == RigAction.Charge)
            {
                targetTilt = 11f * p;
                targetLunge = -0.09f * p;
                targetBob = -0.03f * p;
                k = 16f;
            }
            else if (Action == RigAction.Heavy)
            {
                float windup = Mathf.Clamp01(p / 0.40f);
                float swing = Mathf.Clamp01((p - 0.32f) / 0.22f);
                float recover = Mathf.Clamp01((p - 0.54f) / 0.46f);
                float tilt = Mathf.Lerp(13f * windup, -25f, swing);
                float lunge = Mathf.Lerp(-0.07f * windup, 0.22f, swing);
                targetTilt = Mathf.Lerp(tilt, 0f, recover);
                targetLunge = Mathf.Lerp(lunge, 0f, recover);
                k = 26f;
            }
            else if (WallSlide)
            {
                targetTilt = 7f * WallDir;
                targetLunge = 0.04f * WallDir;
            }
            else if (!Grounded)
            {
                float rising = Mathf.Clamp(VerticalSpeed * 0.06f, -1f, 1f);
                targetTilt = -3f - rising * 4f;
                targetBob = 0.02f;
            }
            else if (Speed01 > 0.06f)
            {
                runPhase += dt * (7f + 9f * Speed01);
                float s = Mathf.Sin(runPhase);
                targetTilt = -3f - 5f * Speed01 + s * 1.6f;
                targetLunge = s * 0.035f * Speed01;
                targetBob = Mathf.Abs(Mathf.Cos(runPhase)) * 0.05f * Speed01;
                k = 18f;
            }
            else
            {
                float breath = Mathf.Sin(idlePhase * 1.25f);
                targetTilt = breath * 1.5f;
                targetBob = breath * 0.012f;
                k = 8f;
            }

            // --- Batch 3: покадровая анимация (если для нужного клипа есть кадры) ---
            bool animApplied = false;
            if (hasBodyAnim)
            {
                AnimClip wantClip = SelectBodyClip();
                Sprite[] frames = ClipFrames(wantClip);
                if (frames != null && frames.Length > 0)
                {
                    if (wantClip != animClip)
                    {
                        animClip = wantClip;
                        animTime = 0f;
                    }

                    int count = frames.Length;
                    int frame;
                    if (wantClip == AnimClip.Attack)
                    {
                        // Удар синхронизирован с ActionPhase (активный кадр), а не с таймером.
                        frame = AttackFrameIndex(count, p, Action, sameAction, prevBodyPhase);
                    }
                    else
                    {
                        float scaled = animTime * ClipFps(wantClip);
                        if (wantClip == AnimClip.Idle || wantClip == AnimClip.Run)
                        {
                            frame = Mathf.FloorToInt(scaled) % count; // loop
                        }
                        else
                        {
                            frame = Mathf.Min(count - 1, Mathf.FloorToInt(scaled)); // one-shot + hold last
                        }

                        if (frame < 0) frame = 0;
                    }

                    frame = Mathf.Clamp(frame, 0, count - 1);
                    frameScale = AnimFrameScale(wantClip, frame);
                    CurrentFrameScale = frameScale;
                    bodyRenderer.sprite = frames[frame];
                    CurrentClip = ClipKey(wantClip);
                    CurrentFrame = frame;
                    CurrentPose = "";
                    animApplied = true;
                    animTime += dt;
                }
                else
                {
                    animClip = AnimClip.None;
                    animTime = 0f;
                    CurrentClip = "";
                    CurrentFrame = -1;
                }
            }

            // --- Фаза 2 (fallback): поза по состоянию, если anim-клипа для него нет ---
            if (!animApplied)
            {
                if (hasBodyPoses)
                {
                    BodyPose wantPose = SelectBodyPose(p, sameAction, prevBodyPhase);
                    Sprite nextSprite = PoseFor(wantPose);
                    if (nextSprite == null)
                    {
                        nextSprite = bodySprite;
                    }

                    if (bodyRenderer.sprite != nextSprite)
                    {
                        bodyRenderer.sprite = nextSprite;
                    }

                    CurrentPose = PoseKey(wantPose);
                }
                else
                {
                    // Ни anim, ни poses: строго body.png + старая процедурная анимация.
                    if (bodyRenderer.sprite != bodySprite)
                    {
                        bodyRenderer.sprite = bodySprite;
                    }

                    CurrentPose = "body";
                }
            }

            bodyPrevAction = Action;
            bodyPrevPhase = p;
            bodyPrevValid = true;

            float blend = 1f - Mathf.Exp(-k * dt);
            curBodyTilt = Mathf.LerpAngle(curBodyTilt, targetTilt, blend);
            curBodyLunge = Mathf.Lerp(curBodyLunge, targetLunge, blend);
            curBodyBob = Mathf.Lerp(curBodyBob, targetBob, blend);
            curBodyRoll = Mathf.LerpAngle(curBodyRoll, targetRoll, 1f - Mathf.Exp(-24f * dt));

            squash = Mathf.MoveTowards(squash, 0f, dt * 4f);
            // При кувырке тело вращается вокруг бёдер: на середине переворота приподнимаем
            // Pivot, чтобы голова не уходила под пол (визуально — кувырок в воздухе).
            float dodgeLift = Mathf.Max(0f, 0.52f * Mathf.Clamp01(-Mathf.Cos(curBodyRoll * Mathf.Deg2Rad)));
            Pivot.localPosition = new Vector3(curBodyLunge, BodyHipHeight + curBodyBob + dodgeLift, 0f);
            Pivot.localRotation = Quaternion.Euler(0f, 0f, curBodyTilt + curBodyRoll);
            Pivot.localScale = Vector3.one;
            // Phase 5A: покадровая нормализация масштаба (frameScale; для поз/body = 1) + squash.
            bodyRenderer.transform.localScale = new Vector3(
                bodyNorm * frameScale * (1f + squash * 0.35f),
                bodyNorm * frameScale * (1f - squash * 0.35f),
                1f);

            float sign = Facing >= 0f ? 1f : -1f;
            Vector3 sc = transform.localScale;
            float magnitude = Mathf.Abs(sc.x);
            transform.localScale = new Vector3(magnitude * sign, sc.y, sc.z);

            // Phase 5A: rim-light дубли всегда совпадают с текущим кадром (anim или pose-fallback).
            SyncRimLight();
        }
    }
}
