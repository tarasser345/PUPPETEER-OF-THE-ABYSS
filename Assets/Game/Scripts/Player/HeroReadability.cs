using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Phase 5: читаемость героя на детальных фонах. Небольшой +12% к визуальному масштабу
    /// (коллайдер не меняется) и мягкая тёмная подложка из fx/glow за героем — фон не спорит
    /// с силуэтом в Фойе, Опере, Мастерской и Коридоре. Светлый контур (rim-light) добавляет PuppetRig.
    /// </summary>
    public static class HeroReadability
    {
        public const float VisualScale = 1.12f;

        static Material auraMaterial;

        public static float AuraAlphaFor(string levelId)
        {
            switch (levelId)
            {
                case "tutorial": return 0.40f;
                case "foyer": return 0.55f;
                case "opera": return 0.55f;
                case "workshop": return 0.55f;
                case "corridor": return 0.48f;
                case "ice": return 0.34f;
                case "trial": return 0.34f;
                case "circus": return 0.30f;
                case "cabinet": return 0.36f;
                default: return 0.30f;
            }
        }

        /// <summary>Мягкая тёмная дымка-подложка: рисуется сразу за героем (sorting Player - 1).</summary>
        public static SpriteRenderer Attach(Transform player, string levelId)
        {
            if (player == null)
            {
                return null;
            }

            Sprite glow = Art.Glow;
            if (glow == null)
            {
                return null;
            }

            // P2-ревью: аура — строго фон за игрой (под врагами/снарядами), а не поверх них и не
            // в один sortingOrder с золотым rim-light (PuppetRig, Player−1=39). Enemy−1 = 19.
            var sr = Util.NewRenderer("HeroReadabilityAura", player, Sorting.Enemy - 1);
            sr.sprite = glow;
            sr.transform.localPosition = new Vector3(0f, 1.15f, 0f);
            sr.transform.localScale = new Vector3(3.2f, 3.7f, 1f);
            sr.color = new Color(0.012f, 0.012f, 0.018f, AuraAlphaFor(levelId));
            sr.sharedMaterial = UnlitAuraMaterial();
            return sr;
        }

        static Material UnlitAuraMaterial()
        {
            if (auraMaterial != null)
            {
                return auraMaterial;
            }

            Shader shader = Shader.Find("Sprites/Default");
            if (shader == null)
            {
                shader = Shader.Find("Unlit/Transparent");
            }

            if (shader == null)
            {
                return null;
            }

            auraMaterial = new Material(shader);
            auraMaterial.name = "Puppeteers_HeroReadabilityAura";
            return auraMaterial;
        }
    }
}