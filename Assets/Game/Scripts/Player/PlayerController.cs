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
        public const float RunSpeed = 6.6f;
        public const float GroundAccel = 95f;
        public const float GroundDecel = 120f;
        public const float AirAccel = 58f;
        public const float AirDecel = 26f;
        public const float Gravity = 46f;
        public const float FallGravityMul = 1.32f;
        public const float MaxFall = 24f;
        public const float JumpSpeed = 15.2f;
        public const float JumpCut = 0.42f;
        public const float CoyoteTime = 0.1f;
        public const float JumpBufferTime = 0.12f;
        public const float WallSlideSpeed = 4.2f;
        public const float WallJumpX = 10.4f;
        public const float WallJumpY = 14.8f;
        public const float WallJumpLock = 0.17f;
        public const float WallCoyote = 0.12f;

        public const float DodgeDuration = 0.36f;
        public const float DodgeSpeed = 15.5f;
        public const float DodgeIFrameStart = 0.04f;
        public const float DodgeIFrameEnd = 0.26f;
        public const float DodgeCooldown = 0.1f;

        public const float ParryDuration = 0.44f;
        public const float ParryWindowStart = 0.02f;
        public const float ParryWindowEnd = 0.21f;
        public const float HeavyChargeMax = 0.9f;

        public const float HurtDuration = 0.3f;
        public const float InvulnAfterHit = 0.85f;

        public const int MaxHearts = 5;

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

        static readonly AttackDef[] LightCombo =
        {
            new AttackDef
            {
                Windup = 0.06f, Active = 0.09f, Recovery = 0.17f, Lunge = 5.2f, Damage = 4,
                Offset = new Vector2(0.72f, 1.02f), Size = new Vector2(1.45f, 1.15f), Knockback = 3.2f
            },
            new AttackDef
            {
                Windup = 0.07f, Active = 0.09f, Recovery = 0.17f, Lunge = 5.6f, Damage = 4,
                Offset = new Vector2(0.78f, 1.0f), Size = new Vector2(1.6f, 1.1f), Knockback = 3.4f
            },
            new AttackDef
            {
                Windup = 0.12f, Active = 0.11f, Recovery = 0.27f, Lunge = 7.0f, Damage = 6,
                Offset = new Vector2(0.86f, 1.0f), Size = new Vector2(1.9f, 1.35f), Knockback = 5.2f
            }
        };

        static readonly AttackDef HeavyAttack = new AttackDef
        {
            Windup = 0.24f, Active = 0.12f, Recovery = 0.34f, Lunge = 8.5f, Damage = 9,
            Offset = new Vector2(0.95f, 1.0f), Size = new Vector2(2.2f, 1.5f), Knockback = 7.5f, Heavy = true
        };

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

        float jumpBuffer;
        float lightBuffer;
        float dodgeBuffer;
        float parryBuffer;

        float invulnTimer;
        float hazardCooldown;

        float dodgeTimer;
        float dodgeDir;
        float dodgeCooldown;

        float parryTimer;

        float attackTime;
        int comboIndex;
        AttackDef currentAttack;
        bool heavyCharging;
        float chargeTime;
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

        public Vector2 Velocity
        {
            get { return velocity; }
        }

        public bool IsDead
        {
            get { return State == ActionState.Dead; }
        }

        public float Health01
        {
            get { return GameSession.MaxPips > 0 ? (float)GameSession.Pips / GameSession.MaxPips : 0f; }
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
            Rig = PuppetRig.Create(transform, Vector3.zero, Color.white, 1f, true, Sorting.Player);
            GameSession.MaxHearts = MaxHearts;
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
        void Update()
        {
            float dt = Time.deltaTime;

            if (TimeFx.Suspended)
            {
                return;
            }

            if (State == ActionState.Dead)
            {
                FeedRig();
                return;
            }

            jumpBuffer -= dt;
            lightBuffer -= dt;
            dodgeBuffer -= dt;
            parryBuffer -= dt;
            invulnTimer -= dt;
            hazardCooldown -= dt;
            dodgeCooldown -= dt;
            controlLock -= dt;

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

            if (lightBuffer > 0f)
            {
                lightBuffer = 0f;
                comboIndex = 0;
                StartAttack(LightCombo[0]);
                return;
            }

            if (GameInput.HeavyPressed)
            {
                heavyCharging = true;
                chargeTime = 0f;
            }

            if (heavyCharging)
            {
                chargeTime += dt;
                if (GameInput.HeavyReleased || chargeTime >= HeavyChargeMax)
                {
                    heavyCharging = false;
                    StartHeavy();
                    return;
                }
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

            if (heavyCharging)
            {
                target *= 0.45f;
                accel *= 0.5f;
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
            int dir = wallDir != 0 ? wallDir : (int)facing;
            velocity = new Vector2(-dir * WallJumpX, WallJumpY);
            facing = -dir;
            controlLock = WallJumpLock;
            wallSlideTimer = 0f;
            wallDir = 0;
            coyoteTimer = 0f;
            jumpBuffer = 0f;
            grounded = false;
            Rig.Squash(-0.3f);
            Vfx.Dust(new Vector2(transform.position.x - dir * 0.4f, transform.position.y + 1f), 6, new Vector2(-dir, 0.35f));
            GameAudio.Play(Sfx.WallJump, 0.55f);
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
            State = ActionState.Dodge;
            dodgeTimer = 0f;
            dodgeCooldown = DodgeCooldown;
            float dir = Mathf.Abs(GameInput.MoveX) > 0.15f ? Mathf.Sign(GameInput.MoveX) : -facing;
            dodgeDir = dir;
            facing = dir;
            heavyCharging = false;
            velocity = new Vector2(dir * DodgeSpeed, 0f);
            Vfx.Ghost(transform.position, facing);
            GameAudio.Play(Sfx.Dodge, 0.55f);
        }

        void DodgeMove(float dt)
        {
            dodgeTimer += dt;
            float t = Mathf.Clamp01(dodgeTimer / DodgeDuration);
            velocity.x = dodgeDir * Mathf.Lerp(DodgeSpeed, DodgeSpeed * 0.22f, t * t);
            velocity.y *= 0.85f;

            if (dodgeTimer >= DodgeDuration)
            {
                State = ActionState.Free;
                velocity.x *= 0.6f;
            }
        }

        // ------------------------------------------------------------------ Атаки
        void StartAttack(AttackDef def)
        {
            State = ActionState.Attack;
            currentAttack = def;
            attackTime = 0f;
            hitThisSwing.Clear();
            Rig.Action = RigAction.Light;
            GameAudio.Play(Sfx.Swing, 0.5f);
        }

        void StartHeavy()
        {
            State = ActionState.Attack;
            currentAttack = HeavyAttack;
            attackTime = 0f;
            hitThisSwing.Clear();
            float charge = Mathf.Clamp01(chargeTime / HeavyChargeMax);
            currentAttack.Damage = HeavyAttack.Damage + Mathf.RoundToInt(charge * 5f);
            currentAttack.Lunge = HeavyAttack.Lunge + charge * 2f;
            GameAudio.Play(Sfx.HeavySwing, 0.6f);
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
            if (lightBuffer > 0f && attackTime > activeStart + 0.02f && comboIndex < LightCombo.Length - 1 && !currentAttack.Heavy)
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
                    currentAttack.Damage,
                    c.bounds.center,
                    new Vector2(facing, 0.12f),
                    currentAttack.Knockback,
                    currentAttack.Heavy ? HitKind.Heavy : HitKind.Light);

                if (staggered)
                {
                    hit.Damage = Mathf.RoundToInt(hit.Damage * 2.2f);
                    hit.Kind = HitKind.Riposte;
                    hit.Knockback *= 1.4f;
                }

                enemy.TryTakeHit(hit);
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
            get { return invulnTimer > 0f || InDodgeIFrames; }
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

            if (source != null)
            {
                source.OnParried(hit.Point);
            }

            velocity.x = -facing * 4.5f;
        }

        void TakeDamage(HitInfo hit)
        {
            GameSession.Damage(hit.Damage);
            invulnTimer = InvulnAfterHit;
            State = ActionState.Hurt;
            heavyCharging = false;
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
            HitInfo hit = HitInfo.Make(4, b.center, new Vector2(-facing, 0.6f), 6f, HitKind.Hazard);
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

            State = ActionState.Dead;
            velocity = new Vector2(-facing * 3f, 6f);
            PhysicsCompat.SetVelocity(rb, velocity);
            Rig.Dead = true;
            Rig.Flash(Palette.Wine, 0.2f);
            TimeFx.Slow(0.25f, 1.6f);
            Vfx.Sparks(transform.position + Vector3.up * 1f, Vector2.up, 24, Palette.Wine);
            GameAudio.Play(Sfx.Death, 1f);
            Game.Hud.ShowDeath();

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
                    Rig.Action = heavyCharging ? RigAction.Charge : RigAction.None;
                    Rig.ActionPhase = heavyCharging ? Mathf.Clamp01(chargeTime / HeavyChargeMax) : 0f;
                    break;
                case ActionState.Dodge:
                    Rig.Action = RigAction.Dodge;
                    Rig.ActionPhase = Mathf.Clamp01(dodgeTimer / DodgeDuration);
                    break;
                case ActionState.Attack:
                    Rig.Action = currentAttack.Heavy ? RigAction.Heavy : RigAction.Light;
                    Rig.ActionPhase = currentAttack.Total > 0f ? Mathf.Clamp01(attackTime / currentAttack.Total) : 0f;
                    break;
                case ActionState.Parry:
                    Rig.Action = RigAction.Parry;
                    Rig.ActionPhase = Mathf.Clamp01(parryTimer / ParryDuration);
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
