using System.Collections;
using UnityEngine;

namespace Puppeteers
{
    public enum EnemyKind
    {
        Grunt,
        Executioner,
        Dummy,
        Guard,
        Usher,
        Porter,
        Conductor,
        Violinist,
        Juggler,
        Strongman,
        Clown,
        Warden,
        Judge,
        Trainee,
        Mirror,
        Chandelier
    }

    /// <summary>
    /// Кукла-противник. Поведение: заметил → сближается → замах (телеграф) → удар → восстановление.
    /// Удар можно парировать — тогда кукла теряет ритм и открывается для добивания.
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D))]
    [RequireComponent(typeof(BoxCollider2D))]
    public class PuppetEnemy : MonoBehaviour, IEnemy
    {
        enum EState
        {
            Idle,
            Chase,
            Windup,
            Strike,
            Recover,
            Stagger,
            Charge,
            Dead
        }

        public EnemyKind Kind;
        public int Souls = 1;
        public bool Elite;

        public int MaxPips = 16;
        public int Pips = 16;
        public int Damage = 3;
        public float MoveSpeed = 2.4f;
        public float DetectRange = 7f;
        public float AttackRange = 1.9f;
        public float WindupTime = 0.48f;
        public float StrikeTime = 0.14f;
        public float RecoverTime = 0.6f;
        public float Cooldown = 1.1f;
        public float StaggerDuration = 1.7f;
        public float KnockbackMul = 1f;
        public Vector2 HitboxOffset = new Vector2(0.75f, 1.05f);
        public Vector2 HitboxSize = new Vector2(1.3f, 1.2f);
        public Color Tint = new Color(0.62f, 0.6f, 0.66f);
        public float Scale = 1f;
        public string HeadSprite = "player/head_staff";
        public string WeaponSprite = "player/baton";
        public float HeadScale = 1f;
        public bool Shield;
        public string ShieldSprite = "";
        public string LocationId;
        public string CostumeId = PuppetCostume.Player;
        public string CharacterId = "";

        // Дальний бой / дистанция — «отличительные черты» новых врагов по локациям.
        public bool RangedAttack;
        public float RangedRange = 8f;
        public float ProjectileSpeed = 12f;
        public int ProjectileDamage = 2;
        public int ProjectileCount = 1;
        public float ProjectileInterval = 0.12f;
        public float KeepDistance;
        public bool ChargeAttack;
        public float ChargeRangeMin = 3f;
        public float ChargeRangeMax = 9f;
        public float ChargeSpeed = 8f;
        public int ChargeDamage = 6;
        public float ChargeWallStun = 1f;
        bool hearing;
        bool rhythmLock;
        bool mirrorCopy;
        float mirrorIdle;
        bool charging;
        Color projectileColor = new Color(0.85f, 0.7f, 0.45f);
        bool firingRanged;
        float lastDist;
        SpriteRenderer shieldRenderer;

        EState state = EState.Idle;
        float timer;
        float cooldown;
        float facing = -1f;
        float knockbackTimer;
        bool hitApplied;
        bool alive = true;

        Rigidbody2D rb;
        BoxCollider2D body;
        SpriteRenderer[] renderers;
        PuppetRig rig;

        public bool IsAlive
        {
            get { return alive && Pips > 0; }
        }

        public bool IsStaggered
        {
            get { return state == EState.Stagger; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public void Setup(EnemyKind kind)
        {
            Kind = kind;

            // Числа врага — из ScriptableObject-таблицы баланса (Resources/Data/GameBalance).
            EnemyBalance data = Balance.Current.FindEnemy(kind);
            if (data != null)
            {
                MaxPips = data.maxPips;
                Damage = data.damage;
                MoveSpeed = data.moveSpeed;
                DetectRange = data.detectRange;
                AttackRange = data.attackRange;
                WindupTime = data.windup;
                StrikeTime = data.strike;
                RecoverTime = data.recover;
                Cooldown = data.cooldown;
                StaggerDuration = data.staggerDuration;
                KnockbackMul = data.knockbackMul;
                HitboxOffset = data.hitboxOffset;
                HitboxSize = data.hitboxSize;
                Tint = data.tint;
                Scale = data.scale;
                Souls = data.souls;
                Elite = data.elite;
                HeadSprite = string.IsNullOrEmpty(data.headSprite) ? "player/head_staff" : data.headSprite;
                WeaponSprite = string.IsNullOrEmpty(data.weaponSprite) ? "player/baton" : data.weaponSprite;
                HeadScale = data.headScale > 0f ? data.headScale : 1f;
                Shield = data.shield;
                ShieldSprite = data.shieldSprite;
                RangedAttack = data.rangedAttack;
                RangedRange = data.rangedRange > 0f ? data.rangedRange : 8f;
                ProjectileSpeed = data.projectileSpeed > 0f ? data.projectileSpeed : 12f;
                ProjectileDamage = data.projectileDamage > 0 ? data.projectileDamage : 2;
                ProjectileCount = data.projectileCount > 0 ? data.projectileCount : 1;
                ProjectileInterval = data.projectileInterval > 0f ? data.projectileInterval : 0.12f;
                KeepDistance = data.keepDistance;
                ChargeAttack = data.chargeAttack;
                ChargeRangeMin = data.chargeRangeMin;
                ChargeRangeMax = data.chargeRangeMax;
                ChargeSpeed = data.chargeSpeed;
                ChargeDamage = data.chargeDamage;
                ChargeWallStun = data.chargeWallStun;
                CostumeId = string.IsNullOrEmpty(data.costumeId)
                    ? PuppetCostume.ForEnemy(kind, LocationId)
                    : data.costumeId;
            }
            else
            {
                CostumeId = PuppetCostume.ForEnemy(kind, LocationId);
            }

            CharacterId = PuppetCostume.CharacterForEnemy(kind, LocationId);

            // Уникальные голова/оружие новых видов (даже если в старом ассете легаси-пути).
            string uniqueHead = UniqueHead(kind);
            if (!string.IsNullOrEmpty(uniqueHead))
            {
                HeadSprite = uniqueHead;
            }

            string uniqueWeapon = UniqueWeapon(kind);
            if (!string.IsNullOrEmpty(uniqueWeapon))
            {
                WeaponSprite = uniqueWeapon;
            }

            if (kind == EnemyKind.Warden && string.IsNullOrEmpty(ShieldSprite))
            {
                ShieldSprite = "weapons/warden_towershield";
            }

            // P1: рывок силача и смотрителя (даже если в старом ассете нет полей).
            if (kind == EnemyKind.Strongman)
            {
                ChargeAttack = true;
                ChargeRangeMin = 4f;
                ChargeRangeMax = 9f;
                ChargeSpeed = 9f;
                ChargeDamage = 7;
                ChargeWallStun = 1.2f;
            }
            else if (kind == EnemyKind.Warden)
            {
                ChargeAttack = true;
                ChargeRangeMin = 3f;
                ChargeRangeMax = 7f;
                ChargeSpeed = 6f;
                ChargeDamage = 6;
                ChargeWallStun = 0.8f;
            }

            // P1: слух слепого судьи — цель выдаёт только шум.
            hearing = kind == EnemyKind.Judge;
            rhythmLock = kind == EnemyKind.Conductor || kind == EnemyKind.Violinist;
            mirrorCopy = kind == EnemyKind.Mirror;

            switch (kind)
            {
                case EnemyKind.Usher:
                    projectileColor = new Color(0.85f, 0.72f, 0.35f);
                    break;
                case EnemyKind.Porter:
                    projectileColor = new Color(0.55f, 0.38f, 0.24f);
                    break;
                case EnemyKind.Violinist:
                    projectileColor = new Color(0.92f, 0.86f, 0.68f);
                    break;
                case EnemyKind.Juggler:
                    projectileColor = new Color(0.86f, 0.45f, 0.45f);
                    break;
                case EnemyKind.Clown:
                    projectileColor = new Color(0.95f, 0.55f, 0.55f);
                    break;
                default:
                    projectileColor = new Color(0.82f, 0.7f, 0.5f);
                    break;
            }

            Pips = MaxPips;
            BuildVisuals();
        }

        void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            body = GetComponent<BoxCollider2D>();
        }

        static string UniqueHead(EnemyKind kind)
        {
            switch (kind)
            {
                case EnemyKind.Usher: return "heads/head_usher";
                case EnemyKind.Porter: return "heads/head_porter";
                case EnemyKind.Conductor: return "heads/head_conductor";
                case EnemyKind.Violinist: return "heads/head_violinist";
                case EnemyKind.Juggler: return "heads/head_juggler";
                case EnemyKind.Clown: return "heads/head_clown";
                case EnemyKind.Warden: return "heads/head_warden";
                case EnemyKind.Judge: return "heads/head_judge";
                case EnemyKind.Trainee: return "heads/head_trainee";
                case EnemyKind.Mirror: return "player/head";
                case EnemyKind.Chandelier: return "heads/head_chandelier";
                default: return "";
            }
        }

        static string UniqueWeapon(EnemyKind kind)
        {
            switch (kind)
            {
                case EnemyKind.Usher: return "weapons/usher_keycane";
                case EnemyKind.Porter: return "weapons/porter_suitcase";
                case EnemyKind.Conductor: return "weapons/conductor_baton";
                case EnemyKind.Violinist: return "weapons/violinist_bow";
                case EnemyKind.Juggler: return "weapons/juggler_pin";
                case EnemyKind.Strongman: return "weapons/strongman_barbell";
                case EnemyKind.Clown: return "weapons/clown_popper";
                case EnemyKind.Warden: return "weapons/warden_mace";
                case EnemyKind.Judge: return "weapons/judge_gavel";
                case EnemyKind.Mirror: return "player/blade";
                case EnemyKind.Chandelier: return "weapons/chandelier_chain";
                default: return "";
            }
        }

        void BuildVisuals()
        {
            gameObject.layer = Layers.Enemy;

            if (body == null)
            {
                body = GetComponent<BoxCollider2D>();
            }

            body.size = new Vector2(0.62f * Scale, 1.75f * Scale);
            body.offset = new Vector2(0f, 0.88f * Scale);

            rb.gravityScale = 3.2f;
            rb.freezeRotation = true;
            rb.interpolation = RigidbodyInterpolation2D.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode2D.Continuous;

            rig = PuppetRig.Create(transform, Vector3.zero, Tint, Scale, true, Sorting.Enemy,
                HeadSprite, HeadScale, false, WeaponSprite, CostumeId, CharacterId);
            renderers = GetComponentsInChildren<SpriteRenderer>(true);

            // Тень под куклой для читаемости силуэта.
            var shadow = Util.NewRenderer("Shadow", transform, Sorting.Level - 1);
            shadow.sprite = Art.Glow;
            shadow.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            shadow.transform.localScale = new Vector3(1.5f * Scale, 0.35f, 1f);
            shadow.color = new Color(0f, 0f, 0f, 0.45f);

            // В body-режиме щит уже нарисован на иллюстрации; старый отдельный рендерер не нужен.
            if (Shield && !rig.BodyMode)
            {
                shieldRenderer = Util.NewRenderer("Shield", transform, Sorting.Enemy + 2);
                if (!string.IsNullOrEmpty(ShieldSprite))
                {
                    shieldRenderer.sprite = Art.Get(ShieldSprite, P.Center);
                    if (shieldRenderer.sprite == Art.Missing)
                    {
                        shieldRenderer.sprite = Art.Solid;
                    }

                    shieldRenderer.color = Color.white;
                    shieldRenderer.transform.localScale = new Vector3(0.55f, 0.82f, 1f);
                    shieldRenderer.transform.localPosition = new Vector3(0.34f, 1.05f, 0f);
                }
                else
                {
                    shieldRenderer.sprite = Art.Solid;
                    shieldRenderer.transform.localScale = new Vector3(0.16f, 0.62f, 1f);
                    shieldRenderer.color = new Color(0.42f, 0.46f, 0.52f);
                }
            }
        }

        // ------------------------------------------------------------------ Update
        void Update()
        {
            if (TimeFx.Suspended)
            {
                return;
            }

            if (CutsceneDirector.IsPlaying)
            {
                return;
            }

            float dt = Time.deltaTime;
            cooldown -= dt;
            timer -= dt;
            knockbackTimer -= dt;

            if (alive)
            {
                Think(dt);
            }

            FeedRig();
        }

        void Think(float dt)
        {
            PlayerController player = Game.Player;
            if (player == null || player.IsDead)
            {
                if (state == EState.Chase || state == EState.Windup || state == EState.Strike)
                {
                    state = EState.Idle;
                }

                return;
            }

            float dx = player.transform.position.x - transform.position.x;
            float dy = player.transform.position.y - transform.position.y;
            float dist = Mathf.Sqrt(dx * dx + dy * dy);
            lastDist = dist;

            switch (state)
            {
                case EState.Idle:
                    facing = Mathf.Abs(dx) > 0.2f ? Mathf.Sign(dx) : facing;
                    bool detected = dist < DetectRange && Mathf.Abs(dy) < 3.5f && (!hearing || IsNoisy(player));
                    if (mirrorCopy)
                    {
                        detected = dist < DetectRange && IsPlayerAttacking(player);
                    }

                    if (detected)
                    {
                        state = EState.Chase;
                        mirrorIdle = 0f;
                        GameAudio.Play(Sfx.Alert, 0.5f);
                    }

                    break;

                case EState.Chase:
                    if (Mathf.Abs(dx) > 0.05f)
                    {
                        facing = Mathf.Sign(dx);
                    }

                    if (mirrorCopy && !IsPlayerAttacking(player))
                    {
                        mirrorIdle += Time.deltaTime;
                        if (mirrorIdle > 1.5f)
                        {
                            state = EState.Idle;
                            cooldown = 0.8f;
                        }
                    }
                    else
                    {
                        mirrorIdle = 0f;
                    }

                    if (hearing && !IsNoisy(player))
                    {
                        state = EState.Idle;
                        cooldown = 0.6f;
                    }
                    else if (dist > DetectRange * 1.5f)
                    {
                        state = EState.Idle;
                    }
                    else if (dist < AttackRange && Mathf.Abs(dy) < 2.2f && cooldown <= 0f
                             && (!rhythmLock || (Rhythm.OnBeat() && !Rhythm.Broken)))
                    {
                        state = EState.Windup;
                        timer = WindupTime;
                        firingRanged = false;
                        GameAudio.Play(Sfx.EnemyWindup, 0.55f);
                    }
                    else if (RangedAttack && cooldown <= 0f && dist <= RangedRange
                             && dist > AttackRange * 1.25f && Mathf.Abs(dy) < 3f)
                    {
                        state = EState.Windup;
                        timer = WindupTime * 1.15f;
                        firingRanged = true;
                        GameAudio.Play(Sfx.EnemyWindup, 0.7f);
                    }
                    else if (ChargeAttack && cooldown <= 0f && dist >= ChargeRangeMin && dist <= ChargeRangeMax
                             && Mathf.Abs(dy) < 2.2f)
                    {
                        state = EState.Windup;
                        timer = 0.55f;
                        firingRanged = false;
                        charging = true;
                        GameAudio.Play(Sfx.Alert, 0.7f);
                    }

                    break;

                case EState.Windup:
                    facing = Mathf.Sign(dx);
                    if (timer <= 0f)
                    {
                        if (firingRanged)
                        {
                            FireRanged(player);
                            firingRanged = false;
                            state = EState.Recover;
                            timer = RecoverTime * 0.6f;
                            cooldown = Cooldown;
                        }
                        else if (charging)
                        {
                            charging = false;
                            state = EState.Charge;
                            timer = 0.55f;
                            hitApplied = false;
                            GameAudio.Play(Sfx.Swing, 0.7f);
                        }
                        else
                        {
                            state = EState.Strike;
                            timer = StrikeTime;
                            hitApplied = false;
                            GameAudio.Play(Sfx.Swing, 0.55f);
                        }
                    }

                    break;

                case EState.Strike:
                    if (!hitApplied)
                    {
                        DoStrike(player);
                    }

                    if (timer <= 0f)
                    {
                        state = EState.Recover;
                        timer = RecoverTime;
                    }

                    break;

                case EState.Recover:
                    if (timer <= 0f)
                    {
                        state = EState.Chase;
                        cooldown = Cooldown;
                    }

                    break;

                case EState.Stagger:
                    if (timer <= 0f)
                    {
                        state = EState.Chase;
                        cooldown = Cooldown * 0.6f;
                    }

                    break;

                case EState.Charge:
                    facing = Mathf.Sign(dx);
                    if (!hitApplied)
                    {
                        Vector2 center = (Vector2)transform.position + new Vector2(0.8f * facing, 1.0f);
                        Collider2D hit = Physics2D.OverlapBox(center, new Vector2(1.6f, 1.6f), 0f, Layers.PlayerMask);
                        if (hit != null)
                        {
                            hitApplied = true;
                            HitInfo info = HitInfo.Make(ChargeDamage, hit.bounds.center,
                                new Vector2(facing, 0.15f), 8f * KnockbackMul, HitKind.Enemy);
                            info.Parryable = true;
                            player.ReceiveAttack(info, this);
                        }
                    }

                    if (timer <= 0f || !HasGroundAhead(facing))
                    {
                        state = timer <= 0f ? EState.Recover : EState.Stagger;
                        timer = timer <= 0f ? RecoverTime : ChargeWallStun;
                        cooldown = Cooldown;
                    }

                    break;
            }
        }

        /// <summary>Шумит ли игрок: бег, прыжок, атака, уклонение. Присед — тишина.</summary>
        static bool IsNoisy(PlayerController player)
        {
            if (player.State == ActionState.Crouch)
            {
                return false;
            }

            Vector2 v = player.Velocity;
            return Mathf.Abs(v.x) > 0.7f || Mathf.Abs(v.y) > 1.2f
                   || player.State == ActionState.Attack || player.State == ActionState.Ranged
                   || player.State == ActionState.Dodge || player.State == ActionState.Slide;
        }

        static bool IsPlayerAttacking(PlayerController player)
        {
            return player.State == ActionState.Attack || player.State == ActionState.Ranged
                   || player.State == ActionState.DownAttack;
        }

        void FireRanged(PlayerController player)
        {
            Vector2 origin = (Vector2)transform.position + new Vector2(0.25f * facing, 1.05f);
            Vector2 aim = ((Vector2)player.transform.position + Vector2.up * 0.9f - origin).normalized;
            int count = Mathf.Clamp(ProjectileCount, 1, 5);
            for (int i = 0; i < count; i++)
            {
                float spread = count > 1 ? Mathf.Lerp(-0.16f, 0.16f, i / (float)(count - 1)) : 0f;
                Vector2 dir = Quaternion.Euler(0f, 0f, spread * Mathf.Rad2Deg) * aim;
                EnemyProjectile.Create(origin + dir * 0.2f, dir, ProjectileSpeed, ProjectileDamage,
                    projectileColor, this);
            }

            GameAudio.Play(Sfx.Swing, 0.45f);
            Vfx.Sparks(origin, aim, 6, projectileColor);
        }

        void DoStrike(PlayerController player)
        {
            Vector2 center = (Vector2)transform.position + new Vector2(HitboxOffset.x * facing, HitboxOffset.y);
            Collider2D hit = Physics2D.OverlapBox(center, HitboxSize, 0f, Layers.PlayerMask);
            if (hit == null)
            {
                return;
            }

            hitApplied = true;
            HitInfo info = HitInfo.Make(
                Damage,
                hit.bounds.center,
                new Vector2(facing, 0.18f),
                6f * KnockbackMul,
                HitKind.Enemy);
            info.Parryable = true;
            player.ReceiveAttack(info, this);
        }

        void FixedUpdate()
        {
            if (rb == null)
            {
                return;
            }

            if (!alive || knockbackTimer > 0f)
            {
                Vector2 v = PhysicsCompat.GetVelocity(rb);
                PhysicsCompat.SetVelocity(rb, new Vector2(v.x * 0.92f, v.y));
                return;
            }

            float targetX = 0f;
            if (state == EState.Chase)
            {
                bool retreat = RangedAttack && KeepDistance > 0f && lastDist < KeepDistance;
                targetX = (retreat ? -facing : facing) * MoveSpeed * (retreat ? 0.65f : 1f);
                if (!HasGroundAhead(retreat ? -facing : facing))
                {
                    targetX = 0f;
                }
            }
            else if (state == EState.Charge)
            {
                targetX = facing * ChargeSpeed;
            }

            Vector2 current = PhysicsCompat.GetVelocity(rb);
            PhysicsCompat.SetVelocity(rb, new Vector2(Mathf.MoveTowards(current.x, targetX, 26f * Time.fixedDeltaTime), current.y));
        }

        bool HasGroundAhead(float dir)
        {
            Vector2 origin = (Vector2)transform.position + new Vector2(dir * 0.55f * Scale, 0.45f);
            RaycastHit2D hit = Physics2D.Raycast(origin, Vector2.down, 1.5f, Layers.GroundMask);
            return hit.collider != null;
        }

        void FeedRig()
        {
            if (rig == null)
            {
                return;
            }

            rig.Facing = facing;
            rig.Grounded = true;
            Vector2 v = PhysicsCompat.GetVelocity(rb);
            rig.Speed01 = Mathf.Clamp01(Mathf.Abs(v.x) / Mathf.Max(0.1f, MoveSpeed));
            rig.VerticalSpeed = v.y;
            rig.Dead = !alive;

            if (shieldRenderer != null)
            {
                shieldRenderer.transform.localPosition = new Vector3(facing * 0.42f * Scale, 0.92f * Scale, 0f);
            }

            switch (state)
            {
                case EState.Windup:
                    rig.Action = RigAction.Charge;
                    rig.ActionPhase = 1f - Mathf.Clamp01(timer / Mathf.Max(0.01f, WindupTime));
                    break;
                case EState.Strike:
                    rig.Action = RigAction.Heavy;
                    rig.ActionPhase = 0.15f;
                    break;
                case EState.Recover:
                    rig.Action = RigAction.Heavy;
                    rig.ActionPhase = 0.75f;
                    break;
                case EState.Stagger:
                    rig.Action = RigAction.Stagger;
                    rig.ActionPhase = Mathf.Clamp01(timer / Mathf.Max(0.01f, StaggerDuration));
                    break;
                case EState.Dead:
                    rig.Action = RigAction.Dead;
                    break;
                default:
                    rig.Action = RigAction.None;
                    break;
            }
        }

        // ------------------------------------------------------------------ Урон
        public bool TryTakeHit(HitInfo hit)
        {
            if (!alive)
            {
                return false;
            }

            // Бутафор-щитоносец: лобовые удары катаной блокируются.
            if (Shield && state != EState.Stagger)
            {
                bool melee = hit.Kind == HitKind.Light || hit.Kind == HitKind.Heavy;
                bool fromFront = (-hit.Direction.x) * facing > 0f;
                if (melee && fromFront)
                {
                    Vfx.Sparks(hit.Point, new Vector2(facing, 0.2f), 10, new Color(0.7f, 0.75f, 0.85f));
                    Vfx.Ring(hit.Point, 0.5f, new Color(0.75f, 0.8f, 0.9f));
                    if (rig != null)
                    {
                        rig.Flash(new Color(0.8f, 0.85f, 0.95f), 0.07f);
                    }

                    if (Game.Camera != null)
                    {
                        Game.Camera.Shake(0.2f);
                    }

                    GameAudio.Play(Sfx.HitLight, 0.5f);
                    return true;
                }
            }

            Pips -= hit.Damage;

            // ГДД: атаки обычных врагов сбиваются слабыми ударами игрока; сильные — нет.
            if (!Elite && (state == EState.Windup || state == EState.Strike))
            {
                state = EState.Recover;
                timer = 0.22f;
                hitApplied = false;
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("popup.stagger");
                }
            }

            if (rig != null)
            {
                rig.Flash(hit.Kind == HitKind.Riposte ? Palette.Candle : Palette.Porcelain, 0.09f);
            }

            if (rb != null)
            {
                PhysicsCompat.SetVelocity(rb, new Vector2(hit.Direction.x * hit.Knockback * KnockbackMul, 3.4f));
                knockbackTimer = 0.22f;
            }

            if (rig != null)
            {
                rig.Squash(0.35f);
            }

            if (Pips <= 0)
            {
                Die(hit);
                return true;
            }

            if (hit.Kind == HitKind.Heavy || hit.Kind == HitKind.Riposte)
            {
                Stagger(0.5f);
            }

            return true;
        }

        public void OnParried(Vector2 point)
        {
            if (!alive)
            {
                return;
            }

            if (Kind == EnemyKind.Conductor)
            {
                // Парирование дирижёра сбивает общий такт Оперы (И7.2).
                Rhythm.Break(3.5f);
                GameAudio.Play(Sfx.Alert, 0.6f);
            }

            Stagger(StaggerDuration);
            rig.Flash(Palette.Candle, 0.14f);
            Vfx.Sparks(point, Vector2.up, 16, Palette.Candle);
            GameAudio.Play(Sfx.Parry, 0.8f);
        }

        void Stagger(float duration)
        {
            state = EState.Stagger;
            timer = duration;
            Pips = Mathf.Max(0, Pips);
            if (rb != null)
            {
                PhysicsCompat.SetVelocity(rb, new Vector2(-facing * 3f, 2.4f));
                knockbackTimer = 0.2f;
            }

            if (rig != null)
            {
                rig.Flash(Palette.Candle, 0.12f);
            }
        }

        void Die(HitInfo hit)
        {
            alive = false;
            state = EState.Dead;
            rig.Dead = true;
            BestiaryPanel.NotifyEnemyKilled(Kind);

            if (Souls > 0)
            {
                GameSession.AddSouls(Souls);
                if (Game.Hud != null)
                {
                    Game.Hud.SetSouls(GameSession.Souls);
                }
            }
            if (rb != null)
            {
                PhysicsCompat.SetVelocity(rb, new Vector2(hit.Direction.x * 4.5f, 5f));
                rb.freezeRotation = false;
            }

            if (body != null)
            {
                body.enabled = false;
            }

            Vfx.Sparks(transform.position + Vector3.up * 1.1f, hit.Direction, 20, Palette.Wine);
            Vfx.Glow(transform.position + Vector3.up * 1f, 2.4f, Palette.Ember, 0.6f);
            GameAudio.Play(Sfx.HitHeavy, 0.7f);
            StartCoroutine(FadeOut());
        }

        IEnumerator FadeOut()
        {
            yield return new WaitForSeconds(1.2f);

            float t = 0f;
            while (t < 0.8f)
            {
                t += Time.deltaTime;
                float k = 1f - t / 0.8f;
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

                if (rig != null)
                {
                    Vector3 p = rig.transform.localPosition;
                    p.y -= Time.deltaTime * 0.6f;
                    rig.transform.localPosition = p;
                }

                yield return null;
            }

            Destroy(gameObject);
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(1f, 0.3f, 0.2f, 0.5f);
            Vector2 center = (Vector2)transform.position + new Vector2(HitboxOffset.x * facing, HitboxOffset.y);
            Gizmos.DrawWireCube(center, HitboxSize);
        }
    }

    /// <summary>Фабрика врагов: создаёт объект нужного вида из ASCII-символа.</summary>
    public static class EnemyFactory
    {
        public static PuppetEnemy Spawn(EnemyKind kind, Transform parent, Vector2 feet, LevelRuntime level)
        {
            var go = new GameObject("Enemy_" + kind);
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(feet.x, feet.y, 0f);
            go.layer = Layers.Enemy;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(0.62f, 1.75f);
            col.offset = new Vector2(0f, 0.88f);

            var rb = go.AddComponent<Rigidbody2D>();
            rb.gravityScale = 3.2f;
            rb.freezeRotation = true;

            var enemy = go.AddComponent<PuppetEnemy>();
            enemy.LocationId = level != null ? level.Def.Id : null;
            enemy.Setup(kind);
            return enemy;
        }
    }
}
