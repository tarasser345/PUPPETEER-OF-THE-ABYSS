using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    public enum ActionState
    {
        Free,
        Dodge,
        Attack,
        Parry,
        Ranged,
        Heal,
        Crouch,
        Slide,
        DownAttack,
        Hurt,
        Dead
    }

    /// <summary>
    /// Управление куклой: движение, отскок от стен, уклонение, комбо из трёх лёгких ударов,
    /// заряжаемая сильная атака и парирование. Вся логика — в одном конечном автомате,
    /// чтобы прототип легко тюнился в одном месте.
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D))]
    [RequireComponent(typeof(BoxCollider2D))]
    public class PlayerController : MonoBehaviour
    {
        // ------------------------------------------------------------------ Тюнинг
        // Все числа живут в ScriptableObject GameBalance (Resources/Data/GameBalance).
        // Свойства ниже сохраняют прежние имена, чтобы остальной геймплейный код не менялся.
        static PlayerBalance P
        {
            get { return Balance.Player; }
        }

        public static float RunSpeed { get { return P.runSpeed; } }
        public static float GroundAccel { get { return P.groundAccel; } }
        public static float GroundDecel { get { return P.groundDecel; } }
        public static float AirAccel { get { return P.airAccel; } }
        public static float AirDecel { get { return P.airDecel; } }
        public static float Gravity { get { return P.gravity; } }
        public static float FallGravityMul { get { return P.fallGravityMul; } }
        public static float MaxFall { get { return P.maxFall; } }
        public static float JumpSpeed { get { return P.jumpSpeed; } }
        public static float JumpCut { get { return P.jumpCut; } }
        public static float CoyoteTime { get { return P.coyoteTime; } }
        public static float JumpBufferTime { get { return P.jumpBufferTime; } }
        public static float WallSlideSpeed { get { return P.wallSlideSpeed; } }
        public static float WallJumpX { get { return P.wallJumpX; } }
        public static float WallJumpY { get { return P.wallJumpY; } }
        public static float WallJumpLock { get { return P.wallJumpLock; } }
        public static float WallCoyote { get { return P.wallCoyote; } }

        public static float DodgeDuration { get { return P.dodgeDuration; } }
        public static float DodgeSpeed { get { return P.dodgeSpeed; } }
        public static float DodgeIFrameStart { get { return P.dodgeIFrameStart; } }
        public static float DodgeIFrameEnd { get { return P.dodgeIFrameEnd; } }
        public static float DodgeCooldown { get { return P.dodgeCooldown; } }

        public static float ParryDuration { get { return P.parryDuration; } }
        public static float ParryWindowStart { get { return P.parryWindowStart; } }
        public static float ParryWindowEnd { get { return P.parryWindowEnd; } }

        public static float HurtDuration { get { return P.hurtDuration; } }
        public static float InvulnAfterHit { get { return P.invulnAfterHit; } }
        public static int MaxHearts { get { return P.maxHearts; } }

        // ------------------------------------------------------------------ Данные атак
        struct AttackDef
        {
            public float Windup;
            public float Active;
            public float Recovery;
            public float Lunge;
            public int Damage;
            public Vector2 Offset;
            public Vector2 Size;
            public float Knockback;
            public bool Heavy;

            public float Total
            {
                get { return Windup + Active + Recovery; }
            }
        }

        static readonly AttackDef[] LightCombo = BuildLightCombo();

        static AttackDef ToDef(AttackBalance source)
        {
            var def = new AttackDef();
            if (source != null)
            {
                def.Windup = source.windup;
                def.Active = source.active;
                def.Recovery = source.recovery;
                def.Lunge = source.lunge;
                def.Damage = source.damage;
                def.Offset = source.offset;
                def.Size = source.size;
                def.Knockback = source.knockback;
            }

            return def;
        }

        static AttackDef[] BuildLightCombo()
        {
            var source = Balance.Player.lightCombo;
            if (source == null || source.Length == 0)
            {
                return new AttackDef[0];
            }

            var defs = new AttackDef[source.Length];
            for (int i = 0; i < source.Length; i++)
            {
                defs[i] = ToDef(source[i]);
            }

            return defs;
        }

        // ------------------------------------------------------------------ Компоненты
        Rigidbody2D rb;
        BoxCollider2D col;
        public PuppetRig Rig { get; private set; }

        // ------------------------------------------------------------------ Состояние
        public ActionState State { get; private set; }
        Vector2 velocity;
        float facing = 1f;

        bool grounded = true;
        float coyoteTimer;
        float wallSlideTimer;
        int wallDir;
        float controlLock;

        // Phase 5: «Нитяное дыхание» — второй прыжок в воздухе (кроме обучающего Закулисья,
        // чтобы не обходить урок wall-jump). Один заряд, обновляется на земле и после отскока.
        const float AirJumpSpeed = 12.8f;
        const int MaxAirJumps = 1;
        int airJumpsLeft = 1;
        static bool airJumpHintShown;

        float jumpBuffer;
        float lightBuffer;
        float dodgeBuffer;
        float parryBuffer;
        float healBuffer;
        float rangedBuffer;

        float invulnTimer;
        float hazardCooldown;

        // Выносливость (ГДД): тратится на уклонение и парирование, регенерируется с задержкой.
        float stamina;
        float staminaRegenTimer;

        // Дальняя атака (ГДД): патроны и перезарядка ударами ближнего боя.
        int ammo;
        int meleeHitsToAmmo;
        float rangedTimer;

        // Лечение (ГДД): заряды хилок и каст.
        int heals;
        float healTimer;

        float dodgeTimer;
        float dodgeDir;
        float dodgeCooldown;

        float parryTimer;

        // Phase 6: «Овация из темноты» — после трёх парирований подряд зал даёт 12 с ускоренной перезарядки.
        float ovationTimer;
        public bool OvationActive { get { return ovationTimer > 0f; } }
        public float OvationTimeLeft { get { return ovationTimer; } }

        float slideTimer;
        float slideDir;
        float downAttackTimer;
        bool downAttackHitGround;
        const float StandHeight = 1.8f;

        float attackTime;
        int comboIndex;
        AttackDef currentAttack;
        bool rangedCastPlayed;
        readonly HashSet<IEnemy> hitThisSwing = new HashSet<IEnemy>();

        float hurtTimer;

        float stepTimer;
        float ghostTimer;

        IInteractable currentInteractable;
        public IInteractable CurrentInteractable
        {
            get { return currentInteractable; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public float Facing
        {
            get { return facing; }
        }

        public Vector2 Velocity
        {
            get { return velocity; }
        }

        /// <summary>Оставшиеся заряды «Нитяного дыхания» (0..1) — для подсказок/QA.</summary>
        public int AirJumpsLeft
        {
            get { return airJumpsLeft; }
        }

        public bool IsDead
        {
            get { return State == ActionState.Dead; }
        }

        public float Health01
        {
            get { return GameSession.MaxPips > 0 ? (float)GameSession.Pips / GameSession.MaxPips : 0f; }
        }

        public int Ammo
        {
            get { return ammo; }
        }

        public int MaxAmmo
        {
            get { return P.rangedAmmoMax + Progression.AmmoBonus; }
        }

        public int Heals
        {
            get { return heals; }
        }

        public int MaxHeals
        {
            get { return P.healCharges + Progression.HealBonus; }
        }

        public float MaxStamina
        {
            get { return P.maxStamina + Progression.StaminaBonus; }
        }

        // ------------------------------------------------------------------ Инициализация
        public static PlayerController Spawn(Vector2 position)
        {
            var go = new GameObject("Player");
            go.layer = Layers.Player;
            go.transform.position = new Vector3(position.x, position.y, 0f);

            var rb = go.AddComponent<Rigidbody2D>();
            rb.gravityScale = 0f;
            rb.freezeRotation = true;
            rb.interpolation = RigidbodyInterpolation2D.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode2D.Continuous;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(0.55f, 1.8f);
            col.offset = new Vector2(0f, 0.9f);

            var pc = go.AddComponent<PlayerController>();
            return pc;
        }

        void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            col = GetComponent<BoxCollider2D>();
            Rig = PuppetRig.Create(transform, Vector3.zero, Color.white, HeroReadability.VisualScale, true, Sorting.Player,
                "player/head", 1.28f, true, "player/blade", null, "player");
            HeroReadability.Attach(transform, GameSession.CurrentLevel);
            if (GameSession.CurrentLevel == "tutorial")
            {
                airJumpHintShown = false;
            }
            GameSession.MaxHearts = MaxHearts;
            stamina = MaxStamina;
            ammo = MaxAmmo;
            heals = MaxHeals;
            if (Game.Hud != null)
            {
                Game.Hud.SetAmmo(ammo, MaxAmmo);
                Game.Hud.SetHeals(heals, MaxHeals);
                Game.Hud.SetSouls(GameSession.Souls);
            }

            if (GameSession.Pips <= 0)
            {
                GameSession.Pips = GameSession.MaxPips;
            }

            State = ActionState.Free;
        }

        void Start()
        {
            if (Game.Camera != null)
            {
                Game.Camera.Target = transform;
            }
        }

        // ------------------------------------------------------------------ Update
        float heartbeatTimer;
        bool lowHealthDucked;

        void UpdateLowHealthAudio(float dt)
        {
            bool low = GameSession.Pips <= 4 && GameSession.Pips > 0;
            if (low)
            {
                heartbeatTimer -= dt;
                if (heartbeatTimer <= 0f)
                {
                    heartbeatTimer = 1.1f;
                    GameAudio.Play(Sfx.Heartbeat, 0.55f);
                }

                if (!lowHealthDucked)
                {
                    lowHealthDucked = true;
                    GameAudio.DuckMusic(0.75f, 0f, 0.6f);
                }
            }
            else if (lowHealthDucked)
            {
                lowHealthDucked = false;
                GameAudio.DuckMusic(1f, 0f, 0.8f);
            }
        }

        void Update()
        {
            float dt = Time.deltaTime;

            if (TimeFx.Suspended)
            {
                return;
            }

            if (CutsceneDirector.IsPlaying)
            {
                velocity.x = 0f;
                FeedRig();
                return;
            }

            if (State == ActionState.Dead)
            {
                FeedRig();
                return;
            }

            UpdateLowHealthAudio(dt);
            jumpBuffer -= dt;
            lightBuffer -= dt;
            dodgeBuffer -= dt;
            parryBuffer -= dt;
            healBuffer -= dt;
            rangedBuffer -= dt;
            invulnTimer -= dt;
            hazardCooldown -= dt;
            dodgeCooldown -= dt;
            controlLock -= dt;
            ovationTimer = Mathf.Max(0f, ovationTimer - Time.unscaledDeltaTime);
            RegenStamina(dt);

            if (Game.Hud != null)
            {
                Game.Hud.SetStamina(Stamina01);
            }

            if (GameInput.JumpPressed)
            {
                jumpBuffer = JumpBufferTime;
            }

            if (GameInput.JumpReleased && velocity.y > 0f && State == ActionState.Free)
            {
                velocity.y *= JumpCut;
            }

            if (GameInput.LightPressed)
            {
                lightBuffer = 0.18f;
            }

            if (GameInput.DodgePressed)
            {
                dodgeBuffer = 0.14f;
            }

            if (GameInput.ParryPressed)
            {
                parryBuffer = 0.14f;
            }

            if (GameInput.HealPressed)
            {
                healBuffer = 0.14f;
            }

            if (GameInput.RangedPressed || GameInput.HeavyPressed)
            {
                rangedBuffer = 0.14f;
            }

            if (GameInput.InteractPressed && currentInteractable != null)
            {
                currentInteractable.Interact(this);
            }

            UpdateInteractable();
            FeedRig();
        }

        void FixedUpdate()
        {
            float dt = Time.fixedDeltaTime;

            if (State == ActionState.Dead)
            {
                PhysicsCompat.SetVelocity(rb, new Vector2(0f, PhysicsCompat.GetVelocity(rb).y));
                return;
            }

            UpdateContacts();

            switch (State)
            {
                case ActionState.Free:
                    FreeMove(dt);
                    break;
                case ActionState.Dodge:
                    DodgeMove(dt);
                    break;
                case ActionState.Attack:
                    AttackMove(dt);
                    break;
                case ActionState.Parry:
                    ParryMove(dt);
                    break;
                case ActionState.Ranged:
                    RangedMove(dt);
                    break;
                case ActionState.Heal:
                    HealMove(dt);
                    break;
                case ActionState.Crouch:
                    CrouchMove(dt);
                    break;
                case ActionState.Slide:
                    SlideMove(dt);
                    break;
                case ActionState.DownAttack:
                    DownAttackMove(dt);
                    break;
                case ActionState.Hurt:
                    HurtMove(dt);
                    break;
            }

            ApplyGravity(dt);
            PhysicsCompat.SetVelocity(rb, velocity);
            CheckHazard();
            CheckFallOut();
        }

        // ------------------------------------------------------------------ Контакты
        void UpdateContacts()
        {
            Bounds b = col.bounds;
            Vector2 feet = new Vector2(b.center.x, b.min.y);
            Vector2 size = new Vector2(b.size.x * 0.8f, 0.12f);

            bool wasGrounded = grounded;
            grounded = Physics2D.OverlapBox(feet + Vector2.down * 0.07f, size, 0f, Layers.StandMask) != null
                        && velocity.y <= 0.1f;

            if (grounded)
            {
                coyoteTimer = CoyoteTime;
                airJumpsLeft = MaxAirJumps;
                if (!wasGrounded)
                {
                    OnLanded();
                }
            }
            else
            {
                coyoteTimer -= Time.fixedDeltaTime;
            }

            wallDir = 0;
            if (!grounded)
            {
                int dir = GameInput.MoveX > 0.15f ? 1 : (GameInput.MoveX < -0.15f ? -1 : 0);
                if (dir != 0)
                {
                    Vector2 probe = new Vector2(b.center.x + dir * (b.extents.x + 0.07f), b.center.y);
                    if (Physics2D.OverlapBox(probe, new Vector2(0.12f, b.size.y * 0.62f), 0f, Layers.GroundMask) != null)
                    {
                        wallDir = dir;
                        wallSlideTimer = WallCoyote;
                    }
                }
            }

            if (grounded)
            {
                wallSlideTimer = 0f;
            }
            else
            {
                wallSlideTimer -= Time.fixedDeltaTime;
            }
        }

        void OnLanded()
        {
            if (Rig != null)
            {
                Rig.Squash(0.55f);
            }

            Vfx.Dust(new Vector2(transform.position.x, transform.position.y + 0.05f), 5, new Vector2(0f, 1f));
            GameAudio.Play(Sfx.Land, 0.5f);
        }

        public bool IsWallSliding
        {
            get { return !grounded && wallDir != 0 && velocity.y < 1f; }
        }

        // ------------------------------------------------------------------ Движение
        public void ApplyGravity(float dt)
        {
            float g = velocity.y < 0f ? Gravity * FallGravityMul : Gravity;
            velocity.y -= g * dt;
            if (velocity.y < -MaxFall)
            {
                velocity.y = -MaxFall;
            }

            // Прижат к полу: не копим падение, пока стоим.
            if (grounded && velocity.y < 0f)
            {
                velocity.y = -2f;
            }
        }

        void FreeMove(float dt)
        {
            if (dodgeBuffer > 0f && dodgeCooldown <= 0f)
            {
                dodgeBuffer = 0f;
                StartDodge();
                return;
            }

            if (parryBuffer > 0f)
            {
                parryBuffer = 0f;
                StartParry();
                return;
            }

            if (healBuffer > 0f)
            {
                healBuffer = 0f;
                StartHeal();
                return;
            }

            if (rangedBuffer > 0f)
            {
                rangedBuffer = 0f;
                StartRanged();
                return;
            }

            if (!grounded && GameInput.Down && lightBuffer > 0f)
            {
                lightBuffer = 0f;
                StartDownAttack();
                return;
            }

            if (grounded && GameInput.Down && lightBuffer <= 0f)
            {
                StartCrouch();
                return;
            }

            if (lightBuffer > 0f)
            {
                lightBuffer = 0f;
                comboIndex = 0;
                StartAttack(LightCombo[0]);
                return;
            }

            float target = GameInput.MoveX * RunSpeed;
            if (controlLock > 0f)
            {
                target = velocity.x;
            }

            float accel;
            if (grounded)
            {
                accel = Mathf.Abs(target) > 0.05f ? GroundAccel : GroundDecel;
            }
            else
            {
                accel = Mathf.Abs(target) > 0.05f ? AirAccel : AirDecel;
            }

            if (GameInput.MoveX != 0f)
            {
                target = GameInput.MoveX * RunSpeed;
            }

            velocity.x = Mathf.MoveTowards(velocity.x, target, accel * dt);

            if (Mathf.Abs(GameInput.MoveX) > 0.15f && controlLock <= 0f && State != ActionState.Attack)
            {
                facing = Mathf.Sign(GameInput.MoveX);
            }

            if (jumpBuffer > 0f)
            {
                if (GameInput.Down && grounded)
                {
                    jumpBuffer = 0f;
                    TryDropThrough();
                    return;
                }

                if (grounded || coyoteTimer > 0f)
                {
                    DoJump();
                }
                else if (wallDir != 0 || wallSlideTimer > 0f)
                {
                    DoWallJump();
                }
                else if (GameSession.CurrentLevel != "tutorial" && airJumpsLeft > 0)
                {
                    DoAirJump();
                }
            }

            if (IsWallSliding)
            {
                velocity.y = Mathf.Max(velocity.y, -WallSlideSpeed);
                ghostTimer -= dt;
                if (ghostTimer <= 0f)
                {
                    ghostTimer = 0.09f;
                    Vfx.Dust(new Vector2(transform.position.x + wallDir * 0.35f, transform.position.y + 0.9f), 1, new Vector2(-wallDir, 0.4f));
                }
            }

            if (grounded && Mathf.Abs(velocity.x) > 1f)
            {
                stepTimer -= dt;
                if (stepTimer <= 0f)
                {
                    stepTimer = Mathf.Lerp(0.34f, 0.2f, Mathf.Abs(velocity.x) / RunSpeed);
                    Vfx.Dust(new Vector2(transform.position.x - facing * 0.1f, transform.position.y + 0.05f), 1, new Vector2(-facing * 0.4f, 0.6f));
                    GameAudio.Play(Sfx.Step, 0.32f);
                }
            }
        }

        void DoJump()
        {
            StandNormal();
            velocity.y = JumpSpeed;
            grounded = false;
            coyoteTimer = 0f;
            jumpBuffer = 0f;
            Rig.Squash(-0.35f);
            Vfx.Dust(new Vector2(transform.position.x, transform.position.y + 0.05f), 4, new Vector2(0f, 0.5f));
            GameAudio.Play(Sfx.Jump, 0.5f);
        }

        void DoWallJump()
        {
            StandNormal();
            int dir = wallDir != 0 ? wallDir : (int)facing;
            velocity = new Vector2(-dir * WallJumpX, WallJumpY);
            facing = -dir;
            controlLock = WallJumpLock;
            wallSlideTimer = 0f;
            wallDir = 0;
            coyoteTimer = 0f;
            jumpBuffer = 0f;
            grounded = false;
            airJumpsLeft = MaxAirJumps;
            Rig.Squash(-0.3f);
            Vfx.Dust(new Vector2(transform.position.x - dir * 0.4f, transform.position.y + 1f), 6, new Vector2(-dir, 0.35f));
            GameAudio.Play(Sfx.WallJump, 0.55f);
        }

        /// <summary>Phase 5: «Нитяное дыхание» — второй прыжок в воздухе с золотым импульсом.</summary>
        void DoAirJump()
        {
            StandNormal();
            airJumpsLeft--;
            grounded = false;
            coyoteTimer = 0f;
            jumpBuffer = 0f;
            velocity.y = AirJumpSpeed;
            Rig.Squash(-0.28f);

            Vector2 p = new Vector2(transform.position.x, transform.position.y + 0.18f);
            Vfx.Ring(p, 0.65f, Palette.Candle);
            Vfx.Glow(p, 1.7f, Palette.Amber, 0.18f);
            Vfx.Dust(p, 5, new Vector2(0f, -0.35f));
            GameAudio.Play(Sfx.Jump, 0.48f);

            if (!airJumpHintShown)
            {
                airJumpHintShown = true;
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("popup.airjump");
                }
            }
        }

        void TryDropThrough()
        {
            Bounds b = col.bounds;
            Vector2 feet = new Vector2(b.center.x, b.min.y - 0.05f);
            Collider2D[] cols = Physics2D.OverlapBoxAll(feet, new Vector2(b.size.x * 0.7f, 0.15f), 0f, Layers.OneWayMask);
            for (int i = 0; i < cols.Length; i++)
            {
                StartCoroutine(DropThrough(cols[i]));
            }
        }

        System.Collections.IEnumerator DropThrough(Collider2D platform)
        {
            if (platform == null)
            {
                yield break;
            }

            platform.enabled = false;
            yield return new WaitForSeconds(0.4f);
            if (platform != null)
            {
                platform.enabled = true;
            }
        }

        void StartDodge()
        {
            StandNormal();
            if (!TrySpendStamina(P.dodgeStaminaCost))
            {
                return;
            }

            State = ActionState.Dodge;
            dodgeTimer = 0f;
            dodgeCooldown = DodgeCooldown;
            float dir = Mathf.Abs(GameInput.MoveX) > 0.15f ? Mathf.Sign(GameInput.MoveX) : -facing;
            dodgeDir = dir;
            facing = dir;
            float dodgeSpeed = DodgeSpeed * Progression.DodgeDistanceMul;
            velocity = new Vector2(dir * dodgeSpeed, 0f);
            Vfx.Ghost(transform.position, facing);
            GameAudio.Play(Sfx.Dodge, 0.55f);
        }

        void DodgeMove(float dt)
        {
            dodgeTimer += dt;
            float t = Mathf.Clamp01(dodgeTimer / DodgeDuration);
            float dodgeSpeed = DodgeSpeed * Progression.DodgeDistanceMul;
            velocity.x = dodgeDir * Mathf.Lerp(dodgeSpeed, dodgeSpeed * 0.22f, t * t);
            velocity.y *= 0.85f;

            if (dodgeTimer >= DodgeDuration)
            {
                State = ActionState.Free;
                velocity.x *= 0.6f;
            }
        }

        // ------------------------------------------------------------------ Присед, подкат, атака вниз
        void SetBodyHeight(float height)
        {
            if (col == null)
            {
                return;
            }

            col.size = new Vector2(0.55f, height);
            col.offset = new Vector2(0f, height * 0.5f);
        }

        void StandNormal()
        {
            SetBodyHeight(StandHeight);
        }

        void StartCrouch()
        {
            if (State == ActionState.Crouch)
            {
                return;
            }

            State = ActionState.Crouch;
            SetBodyHeight(P.crouchHeight);
            velocity.x *= 0.5f;
        }

        void CrouchMove(float dt)
        {
            if (!grounded)
            {
                StandNormal();
                State = ActionState.Free;
                return;
            }

            if (jumpBuffer > 0f)
            {
                jumpBuffer = 0f;
                if (GameInput.Down)
                {
                    TryDropThrough();
                    return;
                }

                StandNormal();
                DoJump();
                return;
            }

            if (dodgeBuffer > 0f && TrySpendStamina(P.slideStaminaCost))
            {
                dodgeBuffer = 0f;
                StartSlide();
                return;
            }

            if (!GameInput.Down)
            {
                StandNormal();
                State = ActionState.Free;
                return;
            }

            float target = GameInput.MoveX * RunSpeed * P.crouchSpeedMul;
            velocity.x = Mathf.MoveTowards(velocity.x, target, GroundAccel * 0.6f * dt);
            if (Mathf.Abs(GameInput.MoveX) > 0.15f)
            {
                facing = Mathf.Sign(GameInput.MoveX);
            }
        }

        void StartSlide()
        {
            State = ActionState.Slide;
            slideTimer = 0f;
            slideDir = Mathf.Abs(GameInput.MoveX) > 0.15f ? Mathf.Sign(GameInput.MoveX) : facing;
            facing = slideDir;
            SetBodyHeight(P.crouchHeight);
            velocity = new Vector2(slideDir * P.slideSpeed, 0f);
            Vfx.Ghost(transform.position, facing);
            GameAudio.Play(Sfx.Dodge, 0.55f);
        }

        void SlideMove(float dt)
        {
            slideTimer += dt;
            float t = Mathf.Clamp01(slideTimer / Mathf.Max(0.01f, P.slideDuration));
            velocity.x = slideDir * Mathf.Lerp(P.slideSpeed, P.slideSpeed * 0.25f, t);

            if (slideTimer < P.slideDuration && wallDir == 0)
            {
                return;
            }

            if (grounded && GameInput.Down)
            {
                State = ActionState.Crouch;
            }
            else
            {
                StandNormal();
                State = ActionState.Free;
            }
        }

        void StartDownAttack()
        {
            State = ActionState.DownAttack;
            downAttackTimer = 0f;
            downAttackHitGround = false;
            hitThisSwing.Clear();
            velocity = new Vector2(velocity.x * 0.2f, -P.downAttackSpeed);
            StandNormal();
            GameAudio.Play(Sfx.Swing, 0.5f);
        }

        void DownAttackMove(float dt)
        {
            downAttackTimer += dt;
            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 60f * dt);

            if (!grounded)
            {
                velocity.y = Mathf.Min(velocity.y, -P.downAttackSpeed);
                DownAttackHitQuery();
                return;
            }

            if (!downAttackHitGround)
            {
                downAttackHitGround = true;
                Vfx.Dust(new Vector2(transform.position.x, transform.position.y + 0.05f), 6, new Vector2(0f, 1f));
                GameAudio.Play(Sfx.Land, 0.6f);
                TimeFx.HitStop(0.04f);
            }

            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 90f * dt);
            if (downAttackTimer > 0.32f)
            {
                State = ActionState.Free;
            }
        }

        void DownAttackHitQuery()
        {
            Vector2 center = (Vector2)transform.position + new Vector2(0f, -0.2f);
            Collider2D[] hits = Physics2D.OverlapBoxAll(center, new Vector2(1.2f, 1.3f), 0f, Layers.EnemyMask);
            for (int i = 0; i < hits.Length; i++)
            {
                Collider2D c = hits[i];
                if (c == null)
                {
                    continue;
                }

                IEnemy enemy = c.GetComponentInParent<IEnemy>();
                if (enemy == null || !enemy.IsAlive || hitThisSwing.Contains(enemy))
                {
                    continue;
                }

                hitThisSwing.Add(enemy);
                int baseDamage = LightCombo.Length > 0 ? LightCombo[0].Damage : 4;
                int damage = Mathf.Max(1, Mathf.RoundToInt(
                    baseDamage * P.downAttackDamageMul * Progression.MeleeDamageMul));
                HitInfo hit = HitInfo.Make(damage, c.bounds.center, new Vector2(0f, -1f), 5.5f, HitKind.Heavy);
                enemy.TryTakeHit(hit);
                OnHitLanded(hit, c.bounds.center);
                velocity.y = 6f;
            }
        }

        // ------------------------------------------------------------------ Атаки
        void StartAttack(AttackDef def)
        {
            StandNormal();
            State = ActionState.Attack;
            currentAttack = def;
            attackTime = 0f;
            hitThisSwing.Clear();
            Rig.Action = RigAction.Light;
            GameAudio.Play(Sfx.Swing, 0.5f);
        }

        void AttackMove(float dt)
        {
            attackTime += dt;
            float activeStart = currentAttack.Windup;
            float activeEnd = currentAttack.Windup + currentAttack.Active;
            float total = currentAttack.Total;

            if (attackTime < activeStart)
            {
                velocity.x = Mathf.MoveTowards(velocity.x, 0f, 60f * dt);
            }
            else if (attackTime < activeEnd)
            {
                velocity.x = facing * currentAttack.Lunge;
                DoHitQuery();
            }
            else
            {
                velocity.x = Mathf.MoveTowards(velocity.x, 0f, 45f * dt);
            }

            // Цепочка комбо: буфер, накопленный во время удара.
            if (lightBuffer > 0f && attackTime > activeStart + 0.02f && comboIndex < LightCombo.Length - 1)
            {
                lightBuffer = 0f;
                comboIndex++;
                StartAttack(LightCombo[comboIndex]);
                return;
            }

            // Отмена восстановления уклонением.
            if (dodgeBuffer > 0f && attackTime > activeEnd + currentAttack.Recovery * 0.35f && dodgeCooldown <= 0f)
            {
                dodgeBuffer = 0f;
                StartDodge();
                return;
            }

            if (attackTime >= total)
            {
                State = ActionState.Free;
                comboIndex = 0;
            }
        }

        void DoHitQuery()
        {
            Vector2 center = (Vector2)transform.position + new Vector2(currentAttack.Offset.x * facing, currentAttack.Offset.y);
            Collider2D[] hits = Physics2D.OverlapBoxAll(center, currentAttack.Size, 0f, Layers.EnemyMask);
            for (int i = 0; i < hits.Length; i++)
            {
                Collider2D c = hits[i];
                if (c == null)
                {
                    continue;
                }

                IEnemy enemy = c.GetComponentInParent<IEnemy>();
                if (enemy == null || !enemy.IsAlive || hitThisSwing.Contains(enemy))
                {
                    continue;
                }

                hitThisSwing.Add(enemy);
                bool staggered = enemy.IsStaggered;

                HitInfo hit = HitInfo.Make(
                    Mathf.Max(1, Mathf.RoundToInt(currentAttack.Damage * Progression.MeleeDamageMul)),
                    c.bounds.center,
                    new Vector2(facing, 0.12f),
                    currentAttack.Knockback,
                    HitKind.Light);

                if (staggered)
                {
                    hit.Damage = Mathf.RoundToInt(hit.Damage * P.riposteDamageMultiplier);
                    hit.Kind = HitKind.Riposte;
                    hit.Knockback *= P.riposteKnockbackMultiplier;
                }

                if (enemy.TryTakeHit(hit))
                {
                    RegisterMeleeHit();
                }

                OnHitLanded(hit, c.bounds.center);
            }
        }

        void OnHitLanded(HitInfo hit, Vector2 point)
        {
            float stop = hit.Kind == HitKind.Riposte ? 0.13f : (hit.Kind == HitKind.Heavy ? 0.09f : 0.055f);
            TimeFx.HitStop(stop);

            if (Game.Camera != null)
            {
                Game.Camera.Shake(hit.Kind == HitKind.Riposte ? 0.55f : 0.28f);
            }

            Color spark = hit.Kind == HitKind.Riposte ? Palette.Candle : Palette.Amber;
            Vfx.Sparks(point, hit.Direction, hit.Kind == HitKind.Riposte ? 18 : 10, spark);
            Vfx.Ring(point, hit.Kind == HitKind.Riposte ? 0.9f : 0.45f, spark);

            if (hit.Kind == HitKind.Riposte)
            {
                Vfx.Slash((Vector2)transform.position + new Vector2(facing * 0.7f, 1f), facing * -35f, 1.6f, Palette.Candle);
                GameAudio.Play(Sfx.Riposte, 0.8f);
                Game.Hud.Popup("popup.riposte");
            }
            else
            {
                GameAudio.Play(hit.Kind == HitKind.Heavy ? Sfx.HitHeavy : Sfx.HitLight, 0.65f);
            }
        }

        // ------------------------------------------------------------------ Парирование
        void StartParry()
        {
            StandNormal();
            if (!TrySpendStamina(P.parryStaminaCost))
            {
                return;
            }

            State = ActionState.Parry;
            parryTimer = 0f;
            velocity.x *= 0.25f;
            Rig.Action = RigAction.Parry;
            GameAudio.Play(Sfx.ParrySwing, 0.4f);
        }

        void ParryMove(float dt)
        {
            parryTimer += dt;
            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 70f * dt);

            if (parryTimer >= ParryDuration)
            {
                State = ActionState.Free;
            }
        }

        // ------------------------------------------------------------------ Дальняя атака (ГДД)
        void StartRanged()
        {
            StandNormal();
            if (ammo <= 0)
            {
                return;
            }

            State = ActionState.Ranged;
            rangedTimer = 0f;
            rangedCastPlayed = false;
            velocity.x *= 0.3f;
            Rig.Action = RigAction.Ranged;
            GameAudio.Play(Sfx.Swing, 0.4f);
        }

        void RangedMove(float dt)
        {
            // Овация из темноты: следующий выстрел заряжается быстрее (×1.25).
            rangedTimer += dt * (ovationTimer > 0f ? 1.25f : 1f);
            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 70f * dt);

            if (!rangedCastPlayed && rangedTimer >= P.rangedCastTime * 0.55f)
            {
                rangedCastPlayed = true;
                FireRanged();
            }

            if (rangedTimer >= P.rangedCastTime)
            {
                State = ActionState.Free;
            }
        }

        void FireRanged()
        {
            if (ammo <= 0)
            {
                return;
            }

            ammo--;
            int lightDamage = LightCombo.Length > 0 ? LightCombo[0].Damage : 4;
            int damage = Mathf.Max(1, Mathf.RoundToInt(P.rangedDamageMultiplier * lightDamage * Progression.RangedDamageMul));

            // Выстрел из-под плаща свободной рукой (без катаны): дуло у бедра, вспышка под полой.
            Vector2 muzzle = (Vector2)transform.position + new Vector2(facing * 0.34f, 0.92f);
            Vector2 spawn = muzzle + new Vector2(facing * 0.35f, 0.08f);
            Projectile.Spawn(spawn, facing, damage);
            Vfx.Glow(muzzle, 1.15f, Palette.Candle, 0.18f);
            Vfx.Sparks(muzzle, new Vector2(facing, 0.15f), 6, Palette.Candle);

            if (Game.Hud != null)
            {
                Game.Hud.SetAmmo(ammo, MaxAmmo);
            }

            if (Game.Camera != null)
            {
                Game.Camera.Shake(0.12f);
            }
        }

        /// <summary>
        /// Phase 6: «Овация из темноты» — 3 парирования подряд (HallVoice.OnParry).
        /// 12 с ускоренной перезарядки: один удар возвращает патрон, выстрел заряжается ×1.25.
        /// </summary>
        public void GrantOvation(float seconds)
        {
            ovationTimer = Mathf.Max(ovationTimer, seconds);
            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.ovation");
            }
        }

        /// <summary>Удар ближнего боя попал по цели: копим удары на восстановление патрона.</summary>
        void RegisterMeleeHit()
        {
            if (ammo >= MaxAmmo)
            {
                meleeHitsToAmmo = 0;
                return;
            }

            meleeHitsToAmmo++;
            int refillHits = ovationTimer > 0f ? 1 : Mathf.Max(1, P.rangedRefillHits);
            if (meleeHitsToAmmo >= refillHits)
            {
                meleeHitsToAmmo = 0;
                ammo++;
                if (Game.Hud != null)
                {
                    Game.Hud.SetAmmo(ammo, MaxAmmo);
                }
            }
        }

        // ------------------------------------------------------------------ Лечение (ГДД)
        void StartHeal()
        {
            StandNormal();
            if (heals <= 0 || GameSession.Pips >= GameSession.MaxPips)
            {
                return;
            }

            State = ActionState.Heal;
            healTimer = 0f;
            velocity.x *= 0.2f;
            GameAudio.Play(Sfx.Swing, 0.35f);
        }

        void HealMove(float dt)
        {
            healTimer += dt;
            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 90f * dt);

            if (healTimer >= P.healCastTime)
            {
                heals--;
                GameSession.HealPips(GameSession.PipsPerHeart * P.healPerUse);
                if (Game.Hud != null)
                {
                    Game.Hud.SetHeals(heals, MaxHeals);
                }

                Vfx.Glow((Vector2)transform.position + new Vector2(0f, 1.35f), 2.2f, Palette.Candle, 0.5f);
                Vfx.HealBurst(transform.position);
                if (Game.Hud != null)
                {
                    Game.Hud.PlayHealFx();
                }

                State = ActionState.Free;
            }
        }

        /// <summary>Костёр/чекпоинт: восстанавливает всё — здоровье, хилки, патроны, выносливость.</summary>
        public void RestoreResources()
        {
            GameSession.HealFull();
            ammo = MaxAmmo;
            heals = MaxHeals;
            stamina = MaxStamina;
            staminaRegenTimer = 0f;

            if (Game.Hud != null)
            {
                Game.Hud.SetAmmo(ammo, MaxAmmo);
                Game.Hud.SetHeals(heals, MaxHeals);
                Game.Hud.SetStamina(1f);
            }
        }

        bool InParryWindow
        {
            get { return State == ActionState.Parry && parryTimer >= ParryWindowStart && parryTimer <= ParryWindowEnd; }
        }

        bool InDodgeIFrames
        {
            get { return State == ActionState.Dodge && dodgeTimer >= DodgeIFrameStart && dodgeTimer <= DodgeIFrameEnd; }
        }

        public bool IsInvulnerable
        {
            get { return invulnTimer > 0f || InDodgeIFrames || InSlideIFrames; }
        }

        bool InSlideIFrames
        {
            get
            {
                return State == ActionState.Slide
                       && slideTimer >= 0.03f
                       && slideTimer <= Mathf.Max(0.05f, P.slideDuration * 0.75f);
            }
        }

        public float Stamina01
        {
            get { return MaxStamina > 0f ? Mathf.Clamp01(stamina / MaxStamina) : 1f; }
        }

        void RegenStamina(float dt)
        {
            if (staminaRegenTimer > 0f)
            {
                staminaRegenTimer -= dt;
                return;
            }

            if (stamina < MaxStamina)
            {
                stamina = Mathf.Min(MaxStamina, stamina + P.staminaRegenPerSecond * dt);
            }
        }

        /// <summary>Пытается потратить выносливость. false — не хватает, действие не начинается.</summary>
        bool TrySpendStamina(float cost)
        {
            if (cost <= 0f)
            {
                return true;
            }

            if (stamina + 0.001f < cost)
            {
                return false;
            }

            stamina -= cost;
            staminaRegenTimer = P.staminaRegenDelay;
            return true;
        }

        // ------------------------------------------------------------------ Получение урона
        /// <summary>Вызывается врагом, когда его хитбокс накрыл игрока. true — удар был парирован.</summary>
        public bool ReceiveAttack(HitInfo hit, IEnemy source)
        {
            if (State == ActionState.Dead)
            {
                return false;
            }

            if (invulnTimer > 0f)
            {
                return false;
            }

            if (InDodgeIFrames)
            {
                Vfx.Dust(hit.Point, 4, Vector2.up);
                return false;
            }

            if (InParryWindow && hit.Parryable)
            {
                ParrySuccess(hit, source);
                return true;
            }

            TakeDamage(hit);
            return false;
        }

        void ParrySuccess(HitInfo hit, IEnemy source)
        {
            TimeFx.HitStop(0.12f);
            TimeFx.Slow(0.32f, 0.28f);

            if (Game.Camera != null)
            {
                Game.Camera.Shake(0.6f);
            }

            Vfx.Ring(hit.Point, 1.25f, Palette.Candle);
            Vfx.Sparks(hit.Point, -hit.Direction, 22, Palette.Candle);
            Vfx.Glow(hit.Point, 3.2f, Palette.Amber, 0.35f);
            Rig.Flash(Palette.Candle, 0.09f);
            Rig.Squash(0.25f);

            GameAudio.Play(Sfx.Parry, 0.9f);
            Game.Hud.Popup("popup.parried");
            HallVoice.OnParry();

            if (source != null)
            {
                source.OnParried(hit.Point);
            }

            velocity.x = -facing * 4.5f;
        }

        void TakeDamage(HitInfo hit)
        {
            StandNormal();

            bool ticketSave = GameSession.RelicTicket && !GameSession.TicketUsed
                              && GameSession.Pips - hit.Damage <= 0;
            if (ticketSave)
            {
                // «Билет в никуда»: смертельный удар отработан, герой встаёт с одним сердцем.
                GameSession.TicketUsed = true;
                GameSession.Pips = GameSession.PipsPerHeart;
                SaveManager.Save();
                Vfx.Flash(Palette.Candle, 0.55f);
                Vfx.HealBurst(transform.position);
                if (Game.Hud != null)
                {
                    Game.Hud.Popup("popup.ticket_save");
                    Game.Hud.PlayHealFx();
                }

                GameAudio.Play(Sfx.Parry, 0.9f);
            }
            else
            {
                GameSession.Damage(hit.Damage);
            }

            invulnTimer = ticketSave ? 2.2f : InvulnAfterHit;
            State = ActionState.Hurt;
            hurtTimer = 0f;

            Vector2 dir = hit.Direction;
            if (dir.sqrMagnitude < 0.01f)
            {
                dir = new Vector2(-facing, 0.2f);
            }

            velocity = new Vector2(dir.x * 7.5f, 5.2f);
            Rig.Flash(Palette.Ember, 0.12f);

            TimeFx.HitStop(0.06f);
            if (Game.Camera != null)
            {
                Game.Camera.Shake(0.7f);
            }

            Vfx.Sparks(hit.Point, dir, 14, Palette.Wine);
            GameAudio.Play(Sfx.Hurt, 0.9f);

            if (Game.Hud != null)
            {
                Game.Hud.OnPlayerDamaged();
            }

            if (GameSession.IsDead)
            {
                Die();
            }
        }

        void HurtMove(float dt)
        {
            hurtTimer += dt;
            velocity.x = Mathf.MoveTowards(velocity.x, 0f, 22f * dt);

            if (hurtTimer >= HurtDuration)
            {
                State = ActionState.Free;
            }
        }

        void CheckHazard()
        {
            if (hazardCooldown > 0f)
            {
                return;
            }

            Bounds b = col.bounds;
            Collider2D hazard = Physics2D.OverlapBox(b.center, new Vector2(b.size.x * 0.8f, b.size.y * 0.9f), 0f, Layers.HazardMask);
            if (hazard == null)
            {
                return;
            }

            hazardCooldown = 1f;
            HitInfo hit = HitInfo.Make(P.hazardDamage, b.center, new Vector2(-facing, 0.6f), 6f, HitKind.Hazard);
            TakeDamage(hit);
        }

        void CheckFallOut()
        {
            if (Game.Level == null)
            {
                return;
            }

            if (transform.position.y < Game.Level.Bounds.min.y - 4f)
            {
                HallVoice.OnPit();
                GameSession.Damage(GameSession.MaxPips);
                Die();
            }
        }

        void Die()
        {
            if (State == ActionState.Dead)
            {
                return;
            }

            StandNormal();
            State = ActionState.Dead;
            velocity = new Vector2(-facing * 3f, 6f);
            PhysicsCompat.SetVelocity(rb, velocity);
            Rig.Dead = true;
            Rig.Flash(Palette.Wine, 0.2f);
            TimeFx.Slow(0.25f, 1.6f);
            Vfx.Sparks(transform.position + Vector3.up * 1f, Vector2.up, 24, Palette.Wine);
            GameAudio.Play(Sfx.Death, 1f);

            // Души теряются сгустком на месте гибели (ГДД); игрок сможет подобрать.
            if (GameSession.Souls > 0)
            {
                SoulPickup.Spawn(transform.position, GameSession.Souls);
                GameSession.Souls = 0;
                if (Game.Hud != null)
                {
                    Game.Hud.SetSouls(0);
                }
            }

            Game.Hud.ShowDeath();
            HallVoice.OnDeath();

            if (Game.Ctx != null && Game.Ctx.Boot != null)
            {
                Game.Ctx.Boot.OnPlayerDied();
            }
        }

        // ------------------------------------------------------------------ Взаимодействие
        void UpdateInteractable()
        {
            Collider2D[] cols = Physics2D.OverlapCircleAll(transform.position + Vector3.up * 0.9f, 2.2f, Layers.InteractMask);
            IInteractable best = null;
            float bestDist = float.MaxValue;

            for (int i = 0; i < cols.Length; i++)
            {
                if (cols[i] == null)
                {
                    continue;
                }

                IInteractable it = cols[i].GetComponentInParent<IInteractable>();
                if (it == null || !it.CanInteract(this))
                {
                    continue;
                }

                float d = Vector2.Distance(transform.position, it.Position);
                if (d < bestDist)
                {
                    bestDist = d;
                    best = it;
                }
            }

            currentInteractable = best;
            if (Game.Hud != null)
            {
                Game.Hud.SetPrompt(best != null ? L.T(best.PromptKey) : null);
            }
        }

        // ------------------------------------------------------------------ Риг
        void FeedRig()
        {
            if (Rig == null)
            {
                return;
            }

            Rig.Facing = facing;
            Rig.Grounded = grounded;
            Rig.VerticalSpeed = velocity.y;
            Rig.WallSlide = IsWallSliding;
            Rig.WallDir = wallDir;
            Rig.Speed01 = Mathf.Clamp01(Mathf.Abs(velocity.x) / RunSpeed);
            Rig.Dead = State == ActionState.Dead;

            switch (State)
            {
                case ActionState.Free:
                    Rig.Action = RigAction.None;
                    Rig.ActionPhase = 0f;
                    break;
                case ActionState.Dodge:
                    Rig.Action = RigAction.Dodge;
                    Rig.ActionPhase = Mathf.Clamp01(dodgeTimer / DodgeDuration);
                    break;
                case ActionState.Attack:
                    Rig.Action = RigAction.Light;
                    Rig.ActionPhase = currentAttack.Total > 0f ? Mathf.Clamp01(attackTime / currentAttack.Total) : 0f;
                    break;
                case ActionState.Parry:
                    Rig.Action = RigAction.Parry;
                    Rig.ActionPhase = Mathf.Clamp01(parryTimer / ParryDuration);
                    break;
                case ActionState.Ranged:
                    Rig.Action = RigAction.Ranged;
                    Rig.ActionPhase = Mathf.Clamp01(rangedTimer / Mathf.Max(0.01f, P.rangedCastTime));
                    break;
                case ActionState.Heal:
                    Rig.Action = RigAction.Parry;
                    Rig.ActionPhase = Mathf.Clamp01(healTimer / Mathf.Max(0.01f, P.healCastTime));
                    break;
                case ActionState.Crouch:
                    Rig.Action = RigAction.None;
                    Rig.ActionPhase = 0f;
                    break;
                case ActionState.Slide:
                    Rig.Action = RigAction.Dodge;
                    Rig.ActionPhase = Mathf.Clamp01(slideTimer / Mathf.Max(0.01f, P.slideDuration));
                    break;
                case ActionState.DownAttack:
                    Rig.Action = RigAction.Heavy;
                    Rig.ActionPhase = 0.5f;
                    break;
                case ActionState.Hurt:
                    Rig.Action = RigAction.Hurt;
                    Rig.ActionPhase = Mathf.Clamp01(hurtTimer / HurtDuration);
                    break;
                case ActionState.Dead:
                    Rig.Action = RigAction.Dead;
                    Rig.ActionPhase = 1f;
                    break;
            }
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = Color.cyan;
            Vector2 center = (Vector2)transform.position + new Vector2(currentAttack.Offset.x * facing, currentAttack.Offset.y);
            Gizmos.DrawWireCube(center, currentAttack.Size);
        }
    }
}
