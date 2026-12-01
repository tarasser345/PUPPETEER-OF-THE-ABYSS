using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Сгусток потерянных душ: остаётся на месте смерти, подбирается при приближении игрока.
    /// Живёт на объекте GameBootstrap, поэтому переживает пересборку уровня при возрождении.
    /// </summary>
    public class SoulPickup : MonoBehaviour
    {
        public static SoulPickup Existing { get; private set; }

        const float CollectRadius = 1.25f;

        int amount;
        SpriteRenderer glow;
        float t;
        bool collected;

        public static SoulPickup Spawn(Vector2 position, int souls)
        {
            if (Existing != null)
            {
                Destroy(Existing.gameObject);
            }

            var go = new GameObject("SoulPickup");
            if (Game.Ctx != null && Game.Ctx.Boot != null)
            {
                go.transform.SetParent(Game.Ctx.Boot.transform, false);
            }

            go.transform.position = new Vector3(position.x, position.y + 0.9f, 0f);

            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Art.Glow;
            sr.color = Palette.Candle;
            sr.sortingOrder = Sorting.Vfx;
            sr.sharedMaterial = Art.AdditiveMaterial();
            go.transform.localScale = Vector3.one * 1.9f;

            var pickup = go.AddComponent<SoulPickup>();
            pickup.amount = souls;
            pickup.glow = sr;

            Existing = pickup;
            return pickup;
        }

        void Update()
        {
            if (collected)
            {
                return;
            }

            t += Time.deltaTime;
            if (glow != null)
            {
                float pulse = 0.75f + 0.25f * Mathf.Sin(t * 4.2f);
                glow.color = new Color(Palette.Candle.r, Palette.Candle.g, Palette.Candle.b, pulse);
                glow.transform.localScale = Vector3.one * (1.8f + 0.2f * Mathf.Sin(t * 2.6f));
            }

            PlayerController player = Game.Player;
            if (player == null || player.IsDead)
            {
                return;
            }

            if (Vector2.Distance(player.transform.position, transform.position) <= CollectRadius)
            {
                Collect();
            }
        }

        void Collect()
        {
            collected = true;
            GameSession.AddSouls(amount);
            if (Game.Hud != null)
            {
                Game.Hud.SetSouls(GameSession.Souls);
                Game.Hud.Popup("popup.souls");
            }

            Vfx.Glow(transform.position, 2.4f, Palette.Candle, 0.5f);
            GameAudio.Play(Sfx.Lantern, 0.7f);
            Destroy(gameObject);
            Existing = null;
        }

        void OnDestroy()
        {
            if (Existing == this)
            {
                Existing = null;
            }
        }
    }
}
