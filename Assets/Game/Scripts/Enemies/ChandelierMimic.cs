using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Люстра-обманка (И7.2): висит под потолком как декор, падает на игрока,
    /// затем «оживает» как враг EnemyKind.Chandelier (цепь, свечи, огонь — по костюму).
    /// </summary>
    public class ChandelierMimic : MonoBehaviour
    {
        Vector2 floor;
        bool dropping;
        float dropSpeed = 7f;
        int dropDamage = 5;
        float triggerRadius = 5f;
        GameObject chain;
        float sway;

        public static ChandelierMimic Create(Transform parent, Vector2 hangPos, Vector2 floorPos)
        {
            var go = new GameObject("ChandelierMimic");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(hangPos.x, hangPos.y, 0f);
            var mimic = go.AddComponent<ChandelierMimic>();
            mimic.floor = floorPos;
            mimic.Build(hangPos);
            return mimic;
        }

        void Build(Vector2 hangPos)
        {
            chain = new GameObject("Chain");
            chain.transform.SetParent(transform, false);
            chain.transform.localPosition = new Vector3(0f, 1.6f, 0f);
            var chainSr = chain.AddComponent<SpriteRenderer>();
            chainSr.sprite = Art.Solid;
            chainSr.color = new Color(0.34f, 0.3f, 0.26f, 0.9f);
            chainSr.sortingOrder = Sorting.DecorBack + 2;
            chain.transform.localScale = new Vector3(0.03f, 3.2f, 1f);

            var body = Util.NewRenderer("Chandelier", transform, Sorting.DecorBack + 3);
            Sprite s = Art.Get("env/chandelier", P.Center);
            body.sprite = s == Art.Missing ? Art.Glow : s;
            body.transform.localScale = new Vector3(1.1f, 1.1f, 1f);
            body.color = new Color(0.9f, 0.82f, 0.62f, 0.95f);

            Vfx.Glow(hangPos, 2.2f, new Color(1f, 0.85f, 0.5f), 1.2f);
        }

        void Update()
        {
            sway += Time.deltaTime;
            transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(sway * 1.3f) * 1.2f);

            if (!dropping)
            {
                PlayerController player = Game.Player;
                if (player != null && !player.IsDead
                    && Vector2.Distance(player.transform.position, transform.position) < triggerRadius)
                {
                    dropping = true;
                    GameAudio.Play(Sfx.Alert, 0.8f);
                }

                return;
            }

            Vector3 pos = transform.position;
            pos.y -= dropSpeed * Time.deltaTime;
            transform.position = pos;
            if (pos.y <= floor.y + 0.9f)
            {
                Land();
            }
        }

        void Land()
        {
            Vector2 point = new Vector2(transform.position.x, floor.y + 0.5f);
            Vfx.Ring(point, 2.2f, new Color(1f, 0.7f, 0.35f));
            Vfx.Sparks(point, Vector2.up, 20, new Color(1f, 0.72f, 0.35f));
            GameAudio.Play(Sfx.HitHeavy, 0.9f);

            PlayerController player = Game.Player;
            if (player != null && !player.IsDead
                && Vector2.Distance(player.transform.position, point) < 2.2f)
            {
                HitInfo hit = HitInfo.Make(dropDamage, point, Vector2.up, 6f, HitKind.Hazard);
                hit.Parryable = false;
                player.ReceiveAttack(hit, null);
            }

            if (Game.Ctx != null)
            {
                PuppetEnemy enemy = EnemyFactory.Spawn(EnemyKind.Chandelier, transform.parent, floor, null);
                enemy.LocationId = "opera";
                if (Game.Ctx.Level != null)
                {
                    Game.Ctx.Level.AddEnemy(enemy);
                }
            }

            Destroy(gameObject);
        }
    }
}
