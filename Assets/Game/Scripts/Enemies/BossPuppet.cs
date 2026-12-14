using System.Collections;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Первый босс — Администратор Кристиан (ГДД). Простые размеренные атаки без комбо,
    /// отдельная шкала здоровья внизу экрана и механика равновесия: накопленный урон по
    /// балансу выводит босса из равновесия и открывает окно для серии ударов.
    /// </summary>
    public class BossPuppet : MonoBehaviour, IEnemy
    {
        enum BState
        {
            Idle,
            Chase,
            Dash,
            Windup,
            Strike,
            Recover,
            Broken,
            Intermission,
            Dead
        }

        public string BossId = "boss.usher";
        public string NameKey = "boss.usher";
        public int Style;

        public int MaxPips = 60;
        public int Pips = 60;

        int damage = 8;
        int souls = 20;
        float moveSpeed;
        float detectRange;
        float attackRange;
        float windupTime;
        float strikeTime;
        float recoverTime;
        float cooldownTime;
        float knockbackMul;
        float scale = 1f;
        Color tint = Color.white;
        Vector2 hitboxOffset;
        Vector2 hitboxSize;

        float poiseMax = 60f;
        float poiseStunDuration = 3f;
        float poiseDecayDelay = 2.5f;
        float poiseDecayPerSecond = 4f;
        float lightPoiseDamage = 7f;
        float heavyPoiseDamage = 18f;
        float parryPoiseDamage = 20f;

        string headSprite = "player/head_boss";
        string costumeId = "";
        string characterId = "";
        string weaponSprite = "player/blade";
        int comboLeft;

        BState state = BState.Idle;
        float timer;
        float cooldownTimer;
        float poise;
        float poiseDelayTimer;
        bool hitApplied;
        bool aggro;
        bool introPlayed;
        bool intermissionPlayed;
        bool lowHpPlayed;
        bool dead;
        float lastParryLineTime = -100f;
        int parryLineFlip;
        float facing = -1f;

        Rigidbody2D rb;
        BoxCollider2D body;
        PuppetRig rig;
        SpriteRenderer[] renderers;

        /// <summary>Текущий босс уровня (для HUD, двери и т.п.).</summary>
        public static BossPuppet Active { get; private set; }

        public bool IsAlive
        {
            get { return !dead && Pips > 0; }
        }

        public bool IsStaggered
        {
            get { return state == BState.Broken; }
        }

        /// <summary>Босс объявил «Антракт» и на время уязвим.</summary>
        public bool InIntermission
        {
            get { return state == BState.Intermission; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public float Health01
        {
            get { return MaxPips > 0 ? Mathf.Clamp01((float)Pips / MaxPips) : 0f; }
        }

        public float Poise01
        {
            get { return poiseMax > 0f ? Mathf.Clamp01(poise / poiseMax) : 0f; }
        }

        public static BossPuppet Spawn(Transform parent, Vector2 feet, string bossId = "boss.usher")
        {
            var go = new GameObject("Boss_" + bossId);
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(feet.x, feet.y, 0f);
            go.layer = Layers.Enemy;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(0.72f, 1.9f);
            col.offset = new Vector2(0f, 0.95f);

            var rb = go.AddComponent<Rigidbody2D>();
            rb.gravityScale = 3.2f;
            rb.freezeRotation = true;
            rb.interpolation = RigidbodyInterpolation2D.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode2D.Continuous;

            var boss = go.AddComponent<BossPuppet>();
            boss.BossId = bossId;
            boss.rb = rb;
            boss.body = col;
            boss.Configure();
            Active = boss;
            return boss;
        }

        void Configure()
        {
            BossBalance data = Balance.Current.FindBoss(BossId);
            if (data != null)
            {
                MaxPips = data.maxPips;
                damage = data.damage;
                souls = data.souls;
                moveSpeed = data.moveSpeed;
                detectRange = data.detectRange;
                attackRange = data.attackRange;
                windupTime = data.windup;
                strikeTime = data.strike;
                recoverTime = data.recover;
                cooldownTime = data.cooldown;
                knockbackMul = data.knockbackMul;
                hitboxOffset = data.hitboxOffset;
                hitboxSize = data.hitboxSize;
                poiseMax = Mathf.Max(1f, data.poiseMax);
                poiseStunDuration = data.poiseStunDuration;
                poiseDecayDelay = data.poiseDecayDelay;
                poiseDecayPerSecond = data.poiseDecayPerSecond;
                lightPoiseDamage = data.lightPoiseDamage;
                heavyPoiseDamage = data.heavyPoiseDamage;
                parryPoiseDamage = data.parryPoiseDamage;
                scale = data.scale;
                tint = data.tint;
                Style = data.style;
                NameKey = string.IsNullOrEmpty(data.nameKey) ? "boss.usher" : data.nameKey;
                headSprite = BossHeadSprite(BossId, data.headSprite);
                weaponSprite = BossWeaponSprite(BossId);
                costumeId = string.IsNullOrEmpty(data.costumeId) ? PuppetCostume.ForBoss(BossId) : data.costumeId;
            }
            else
            {
                costumeId = PuppetCostume.ForBoss(BossId);
            }

            characterId = PuppetCostume.CharacterForBoss(BossId);

            Pips = MaxPips;
            BuildVisuals();

            if (Game.Hud != null)
            {
                Game.Hud.HideBossBar();
            }
        }

        /// <summary>Голова босса: новые нарисованные головы для Кристиана и Тени, старые — для Рихтера/Бонни.</summary>
        static string BossHeadSprite(string bossId, string dataHead)
        {
            if (bossId == "boss.usher")
            {
                return "heads/head_boss";
            }

            if (bossId == "boss.shadow")
            {
                return "heads/head_player_final";
            }

            if (bossId == "boss.puppeteer")
            {
                return "heads/head_puppeteer";
            }

            // Мистер Блэк (Акт III): цилиндр с круглым стеклом — «очки» дворца.
            if (bossId == "boss.black")
            {
                return "heads/head_usher";
            }

            // Истинная форма Кукловода (финал): та же голова, другой BossId.
            if (bossId == "boss.director")
            {
                return "heads/head_puppeteer";
            }

            return string.IsNullOrEmpty(dataHead) ? "player/head_boss" : dataHead;
        }

        /// <summary>Своё оружие у каждого босса (нарисовано агентом-художником).</summary>
        static string BossWeaponSprite(string bossId)
        {
            switch (bossId)
            {
                case "boss.usher":
                    return "weapons/boss_usher_bell";
                case "boss.richter":
                    return "weapons/boss_richter_baton";
                case "boss.bonnie":
                    return "weapons/boss_bonnie_popper";
                case "boss.puppeteer":
                    return "weapons/weapon_needle";
                case "boss.black":
                    return "weapons/usher_keycane";
                case "boss.director":
                    return "weapons/weapon_scissors";
                default:
                    return "player/blade";
            }
        }

        void BuildVisuals()
        {
            if (body == null)
            {
                body = GetComponent<BoxCollider2D>();
            }

            body.size = new Vector2(0.72f * scale, 1.9f * scale);
            body.offset = new Vector2(0f, 0.95f * scale);

            bool withScarf = costumeId == PuppetCostume.Shadow || costumeId == PuppetCostume.BossPuppeteer;
            rig = PuppetRig.Create(transform, Vector3.zero, tint, scale, true, Sorting.Enemy,
                headSprite, 1.15f, withScarf, weaponSprite, costumeId, characterId);
            // У новых боссов Акта III костюмы переиспользованы: собственный тинт
            // (холодный у Блэка, золотой у Истинной формы) накладываем поверх костюма.
            if (!rig.BodyMode && (BossId == "boss.black" || BossId == "boss.director"))
            {
                rig.SetTint(tint);
            }

            renderers = GetComponentsInChildren<SpriteRenderer>(true);

            var shadow = Util.NewRenderer("Shadow", transform, Sorting.Level - 1);
            shadow.sprite = Art.Glow;
            shadow.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            shadow.transform.localScale = new Vector3(1.9f * scale, 0.4f, 1f);
            shadow.color = new Color(0f, 0f, 0f, 0.5f);
        }

        void Update()
        {
            if (TimeFx.Suspended || dead || CutsceneDirector.IsPlaying)
            {
                return;
            }

            float dt = Time.deltaTime;
            timer -= dt;
            cooldownTimer -= dt;

            if (state == BState.Broken)
            {
                if (timer <= 0f)
                {
                    state = BState.Chase;
                }
            }
            else if (poise > 0f)
            {
                poiseDelayTimer -= dt;
                if (poiseDelayTimer <= 0f)
                {
                    poise = Mathf.Max(0f, poise - poiseDecayPerSecond * dt);
                }
            }

            // «Антракт»: на половине здоровья босс объявляет паузу и на время становится уязвим.
            if (!intermissionPlayed && aggro && !dead && Pips > 0 && Pips <= MaxPips / 2)
            {
                intermissionPlayed = true;
                state = BState.Intermission;
                timer = 2.4f;
                StopMoving();
                hitApplied = true;
                if (Game.Hud != null)
                {
                    Game.Hud.Popup(BossId == "boss.shadow" ? "popup.shadow_intermission" : "popup.intermission");
                    Game.Hud.ShowSubtitle("cutscene." + BossPrefix() + ".intermission", 2.4f);
                }

                GameAudio.Play(Sfx.Alert, 0.8f);
            }

            // Низкое здоровье: один раз за бой босс говорит реплику.
            if (!lowHpPlayed && aggro && !dead && Health01 <= 0.25f)
            {
                lowHpPlayed = true;
                if (Game.Hud != null)
                {
                    Game.Hud.ShowSubtitle("cutscene." + BossPrefix() + ".lowhp", 2.4f);
                }
            }

            Think();

            if (aggro && Game.Hud != null)
            {
                Game.Hud.SetBossBar(Health01);
                if (GameSession.RelicMonocle)
                {
                    Game.Hud.ShowBossPoise();
                    Game.Hud.SetBossPoise(Poise01);
                }
            }

            FeedRig();
        }

        void Think()
        {
            PlayerController player = Game.Player;
            if (player == null || player.IsDead)
            {
                StopMoving();
                return;
            }

            float dx = player.transform.position.x - transform.position.x;
            float dy = player.transform.position.y - transform.position.y;
            float dist = Mathf.Sqrt(dx * dx + dy * dy);

            switch (state)
            {
                case BState.Idle:
                    if (!introPlayed && dist < 9.5f)
                    {
                        introPlayed = true;

                        // Секретный теневой босс выходит без кат-сцены — сразу в бой.
                        if (BossId == "boss.shadow")
                        {
                            EnterAggro();
                            return;
                        }

                        if (CutsceneDirector.Instance != null)
                        {
                            CutsceneDirector.Instance.PlayBossIntro(this, OnIntroFinished);
                            return;
                        }

                        EnterAggro();
                        return;
                    }

                    if (dist < detectRange)
                    {
                        EnterAggro();
                    }

                    break;

                case BState.Chase:
                    if (Mathf.Abs(dx) > 0.05f)
                    {
                        facing = Mathf.Sign(dx);
                    }

                    if (dist > attackRange && Mathf.Abs(dy) < 3.2f)
                    {
                        MoveHorizontally(facing * moveSpeed);
                    }
                    else
                    {
                        StopMoving();
                    }

                    if (dist < attackRange && Mathf.Abs(dy) < 2.6f && cooldownTimer <= 0f)
                    {
                        comboLeft = Style == 0 ? 0 : (Style == 1 ? 1 : 2);
                        state = BState.Windup;
                        timer = windupTime * (Style == 0 ? 1f : Style == 1 ? 0.85f : 0.7f);
                        StopMoving();
                        GameAudio.Play(Sfx.EnemyWindup, 0.7f);
                    }
                    else if (Style >= 1 && dist > (Style == 2 ? 3.5f : 4.5f) && dist < (Style == 2 ? 12f : 10f)
                             && Mathf.Abs(dy) < 2.2f && cooldownTimer <= 0f)
                    {
                        state = BState.Dash;
                        timer = Style == 2 ? 0.26f : 0.32f;
                        facing = dx > 0f ? 1f : -1f;
                        GameAudio.Play(Sfx.EnemyWindup, 0.5f);
                    }

                    break;

                case BState.Dash:
                    MoveHorizontally(facing * (Style == 2 ? 18f : 15f));
                    if (timer <= 0f)
                    {
                        state = BState.Windup;
                        timer = windupTime * (Style == 2 ? 0.55f : 0.7f);
                        StopMoving();
                    }

                    break;

                case BState.Windup:
                    StopMoving();
                    if (player.transform.position.x > transform.position.x)
                    {
                        facing = 1f;
                    }
                    else
                    {
                        facing = -1f;
                    }

                    if (timer <= 0f)
                    {
                        state = BState.Strike;
                        timer = strikeTime;
                        hitApplied = false;
                        GameAudio.Play(Sfx.HitHeavy, 0.8f);
                    }

                    break;

                case BState.Strike:
                    StopMoving();
                    if (!hitApplied)
                    {
                        hitApplied = true;
                        DoHitQuery();
                    }

                    if (timer <= 0f)
                    {
                        if (Style >= 1 && comboLeft > 0 && Mathf.Abs(player.transform.position.x - transform.position.x) < attackRange * 1.6f)
                        {
                            comboLeft--;
                            state = BState.Windup;
                            timer = windupTime * (Style == 2 ? 0.4f : 0.55f);
                            GameAudio.Play(Sfx.EnemyWindup, 0.6f);
                        }
                        else
                        {
                            state = BState.Recover;
                            timer = recoverTime;
                        }
                    }

                    break;

                case BState.Recover:
                    StopMoving();
                    if (timer <= 0f)
                    {
                        state = BState.Chase;
                        cooldownTimer = cooldownTime;
                    }

                    break;

                case BState.Intermission:
                    StopMoving();
                    if (timer <= 0f)
                    {
                        state = BState.Chase;
                        cooldownTimer = cooldownTime * 0.6f;
                        if (Game.Hud != null)
                        {
                            Game.Hud.HideSubtitle();
                        }
                    }

                    break;
            }
        }

        void EnterAggro()
        {
            aggro = true;
            state = BState.Chase;
            GameAudio.Play(Sfx.Alert, 0.8f);
            GameAudio.PlayTheme(GameAudio.ThemeForBoss(BossId), 1.5f);
            if (Game.Hud != null)
            {
                Game.Hud.ShowBossBar(NameKey);
                Game.Hud.SetBossBar(Health01);
            }
        }

        void OnIntroFinished()
        {
            EnterAggro();
        }

        void MoveHorizontally(float speed)
        {
            if (rb == null)
            {
                return;
            }

            Vector2 v = PhysicsCompat.GetVelocity(rb);
            v.x = speed;
            PhysicsCompat.SetVelocity(rb, v);
        }

        void StopMoving()
        {
            if (rb == null)
            {
                return;
            }

            Vector2 v = PhysicsCompat.GetVelocity(rb);
            v.x = Mathf.MoveTowards(v.x, 0f, Time.deltaTime * 30f);
            PhysicsCompat.SetVelocity(rb, v);
        }

        void DoHitQuery()
        {
            Vector2 center = (Vector2)transform.position + new Vector2(hitboxOffset.x * facing, hitboxOffset.y);
            Collider2D[] hits = Physics2D.OverlapBoxAll(center, hitboxSize, 0f, Layers.PlayerMask);
            for (int i = 0; i < hits.Length; i++)
            {
                if (hits[i] == null)
                {
                    continue;
                }

                PlayerController player = hits[i].GetComponentInParent<PlayerController>();
                if (player == null || player.IsDead)
                {
                    continue;
                }

                HitInfo hit = HitInfo.Make(damage, player.transform.position,
                    new Vector2(facing, 0.15f), 7f * knockbackMul, HitKind.Enemy);
                player.ReceiveAttack(hit, this);
                return;
            }
        }

        // ------------------------------------------------------------------ Урон
        public bool TryTakeHit(HitInfo hit)
        {
            if (!IsAlive)
            {
                return false;
            }

            Pips = Mathf.Max(0, Pips - hit.Damage);
            AddPoise(hit.Kind == HitKind.Heavy ? heavyPoiseDamage : lightPoiseDamage);

            if (rig != null)
            {
                rig.Flash(hit.Kind == HitKind.Riposte ? Palette.Candle : Palette.Porcelain, 0.1f);
                rig.Squash(0.25f);
            }

            if (aggro && Game.Hud != null)
            {
                Game.Hud.SetBossBar(Health01);
                if (GameSession.RelicMonocle)
                {
                    Game.Hud.ShowBossPoise();
                    Game.Hud.SetBossPoise(Poise01);
                }
            }

            if (Pips <= 0)
            {
                Die(hit);
                return true;
            }

            return true;
        }

        public void OnParried(Vector2 point)
        {
            if (!IsAlive)
            {
                return;
            }

            AddPoise(parryPoiseDamage);
            if (rig != null)
            {
                rig.Flash(Palette.Candle, 0.15f);
            }

            Vfx.Sparks(point, Vector2.up, 18, Palette.Candle);
            GameAudio.Play(Sfx.Parry, 0.85f);

            if (Time.unscaledTime - lastParryLineTime > 13f)
            {
                lastParryLineTime = Time.unscaledTime;
                parryLineFlip++;
                string line = parryLineFlip % 2 == 0 ? "parry2" : "parry1";
                if (Game.Hud != null)
                {
                    Game.Hud.ShowSubtitle(BossVoiceKey("cutscene." + BossPrefix() + "." + line), 1.6f);
                }
            }
        }

        string BossPrefix()
        {
            switch (BossId)
            {
                case "boss.richter":
                    return "richter";
                case "boss.bonnie":
                    return "bonnie";
                case "boss.shadow":
                    return "shadow";
                case "boss.puppeteer":
                    return "puppeteer";
                case "boss.black":
                    return "black";
                case "boss.director":
                    return "director";
                default:
                    return "usher";
            }
        }

        static string BossVoiceKey(string key)
        {
            return key;
        }

        void AddPoise(float amount)
        {
            if (state == BState.Broken || !IsAlive)
            {
                return;
            }

            poise = Mathf.Min(poiseMax, poise + Mathf.Max(0f, amount));
            poiseDelayTimer = poiseDecayDelay;

            if (poise >= poiseMax)
            {
                BreakPoise();
            }
        }

        void BreakPoise()
        {
            state = BState.Broken;
            timer = poiseStunDuration;
            poise = 0f;
            StopMoving();

            if (rig != null)
            {
                rig.Flash(Palette.Candle, 0.2f);
                rig.Squash(0.45f);
            }

            Vfx.Ring((Vector2)transform.position + Vector2.up * 1.1f, 2.4f, Palette.Candle);
            Vfx.Sparks((Vector2)transform.position + Vector2.up * 1.2f, Vector2.up, 22, Palette.Candle);
            GameAudio.Play(Sfx.Parry, 0.9f);

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.stagger");
            }
        }

        void Die(HitInfo hit)
        {
            dead = true;
            state = BState.Dead;
            Active = null;

            GameSession.AddSouls(souls);
            if (BossId == "boss.richter")
            {
                GameSession.RichterDefeated = true;
                GameSession.RelicMonocle = true;
            }
            else if (BossId == "boss.bonnie")
            {
                GameSession.BonnieDefeated = true;
                GameSession.RelicTicket = true;
            }
            else if (BossId == "boss.shadow")
            {
                GameSession.ShadowDefeated = true;
            }
            else if (BossId == "boss.puppeteer")
            {
                GameSession.PuppeteerDefeated = true;
            }
            else if (BossId == "boss.black")
            {
                GameSession.BlackDefeated = true;
                GameSession.RelicGlasses = true;
            }
            else if (BossId == "boss.director")
            {
                GameSession.DirectorDefeated = true;
            }
            else
            {
                GameSession.BossDefeated = true;
            }

            SaveManager.Save();
            if (Game.Hud != null)
            {
                Game.Hud.SetSouls(GameSession.Souls);
                Game.Hud.HideBossBar();
                if (BossId == "boss.shadow")
                {
                    Game.Hud.Popup("popup.shadow_win");
                }
            }

            if (BossId != "boss.shadow" && CutsceneDirector.Instance != null)
            {
                HallVoice.OnBossVictory(BossId);
                CutsceneDirector.Instance.PlayVictory(this);
            }
            else if (BossId == "boss.shadow")
            {
                StartCoroutine(ShadowVictoryVoice());
            }

            if (rig != null)
            {
                rig.Dead = true;
                rig.Flash(Palette.Wine, 0.25f);
            }

            if (body != null)
            {
                body.enabled = false;
            }

            if (rb != null)
            {
                PhysicsCompat.SetVelocity(rb, new Vector2(hit.Direction.x * 2.5f, 4.2f));
                rb.freezeRotation = false;
            }

            Vfx.Sparks(transform.position + Vector3.up * 1.4f, hit.Direction, 28, Palette.Candle);
            Vfx.Glow(transform.position + Vector3.up * 1.2f, 4f, Palette.Ember, 0.9f);
            GameAudio.Play(Sfx.Death, 0.9f);
            TimeFx.Slow(0.35f, 1.2f);

            StartCoroutine(FadeOut());
        }

        /// <summary>Реплики Тени после победы (без кат-сцены).</summary>
        System.Collections.IEnumerator ShadowVictoryVoice()
        {
            yield return new WaitForSecondsRealtime(0.4f);
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("cutscene.shadow.victory1", 2.2f);
            }

            yield return new WaitForSecondsRealtime(2.4f);
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("cutscene.shadow.victory2", 2.6f);
            }
        }

        IEnumerator FadeOut()
        {
            yield return new WaitForSeconds(1.4f);

            float t = 0f;
            while (t < 1.1f)
            {
                t += Time.deltaTime;
                float k = 1f - t / 1.1f;
                for (int i = 0; i < renderers.Length; i++)
                {
                    if (renderers[i] == null)
                    {
                        continue;
                    }

                    Color c = renderers[i].color;
                    c.a = k;
                    renderers[i].color = c;
                }

                yield return null;
            }

            Destroy(gameObject);
        }

        void FeedRig()
        {
            if (rig == null)
            {
                return;
            }

            rig.Facing = facing;
            rig.Grounded = true;
            rig.VerticalSpeed = 0f;
            rig.Speed01 = state == BState.Chase ? 1f : 0f;
            rig.Dead = dead;

            switch (state)
            {
                case BState.Windup:
                    rig.Action = RigAction.Heavy;
                    rig.ActionPhase = Mathf.Clamp01(1f - timer / Mathf.Max(0.01f, windupTime));
                    break;
                case BState.Strike:
                    rig.Action = RigAction.Heavy;
                    rig.ActionPhase = 1f;
                    break;
                case BState.Dash:
                    rig.Action = RigAction.Dodge;
                    rig.ActionPhase = 0.5f;
                    break;
                case BState.Broken:
                    rig.Action = RigAction.Stagger;
                    rig.ActionPhase = Mathf.Clamp01(timer / Mathf.Max(0.01f, poiseStunDuration));
                    break;
                case BState.Intermission:
                    rig.Action = RigAction.Stagger;
                    rig.ActionPhase = Mathf.Clamp01(timer / 2.4f);
                    break;
                case BState.Dead:
                    rig.Action = RigAction.Dead;
                    break;
                default:
                    rig.Action = RigAction.None;
                    break;
            }
        }

        void OnDestroy()
        {
            if (Active == this)
            {
                Active = null;
            }
        }
    }
}
