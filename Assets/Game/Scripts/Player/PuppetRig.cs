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

        public static PuppetRig Create(Transform parent, Vector3 localPos, Color tint, float scale, bool withWeapon,
            int sortingBase, string headSprite = "player/head", float headScale = 1f, bool withScarf = true,
            string weaponSprite = "player/blade", string costumeId = null)
        {
            var go = new GameObject("PuppetRig");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = new Vector3(scale, scale, 1f);

            var rig = go.AddComponent<PuppetRig>();
            rig.SortingBase = sortingBase;
            rig.CostumeId = string.IsNullOrEmpty(costumeId) ? PuppetCostume.Player : costumeId;
            rig.Build(withWeapon, headSprite, headScale, withScarf, weaponSprite);
            bool costumed = PuppetCostume.Exists(rig.CostumeId);
            if (costumed)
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
            renderers = GetComponentsInChildren<SpriteRenderer>(true);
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

            Animate(dt);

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
    }
}
