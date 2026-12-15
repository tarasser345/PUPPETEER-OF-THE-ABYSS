using UnityEngine;

namespace Puppeteers
{
    /// <summary>Программка/записка на уровне (идея агента «программки-лор»). По E открывает LorePanel.</summary>
    public class Playbill : MonoBehaviour, IInteractable
    {
        string titleKey;
        string bodyKey;

        public string PromptKey
        {
            get { return "interact.playbill"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static Playbill Create(Transform parent, Vector2 floor, string titleKey, string bodyKey)
        {
            var go = new GameObject("Playbill");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(1.4f, 2f);
            col.offset = new Vector2(0f, 1f);

            var bill = go.AddComponent<Playbill>();
            bill.titleKey = titleKey;
            bill.bodyKey = bodyKey;
            bill.Build();
            return bill;
        }

        void Build()
        {
            // Пюпитр: тонкая тёмная стойка из общего «твёрдого» спрайта, ПОЗАДИ листа.
            // Art.Solid — 4x4 юнита, поэтому localScale = желаемый размер / 4.
            var stand = Util.NewRenderer("Stand", transform, Sorting.DecorBack + 2);
            stand.sprite = Art.Solid;
            stand.transform.localPosition = new Vector3(0f, 0.74f, 0f);
            stand.transform.localScale = new Vector3(0.030f, 0.370f, 1f);
            stand.color = new Color(0.30f, 0.22f, 0.16f);

            var baseFoot = Util.NewRenderer("Base", transform, Sorting.DecorBack + 2);
            baseFoot.sprite = Art.Solid;
            baseFoot.transform.localPosition = new Vector3(0f, 0.04f, 0f);
            baseFoot.transform.localScale = new Vector3(0.130f, 0.025f, 1f);
            baseFoot.color = new Color(0.24f, 0.18f, 0.13f);

            // Сам лист программки. W5: для ice/corridor/cabinet сначала отдельная живописная
            // программка posters/playbill_<id>.png; если её ещё нет — прежняя афиша из PosterFor(titleKey).
            Sprite poster = Art.Missing;
            string paintedKey = PaintedPosterFor(titleKey);
            if (!string.IsNullOrEmpty(paintedKey))
            {
                poster = Art.Get(paintedKey, P.Center);
            }

            if (poster == Art.Missing)
            {
                poster = Art.Get(PosterFor(titleKey), P.Center);
            }

            if (poster != Art.Missing)
            {
                float targetHeight = 1.12f;
                float scale = targetHeight / Mathf.Max(0.01f, poster.bounds.size.y);
                float sheetWidth = scale * poster.bounds.size.x;

                // Изящная рамка-подложка чуть больше листа.
                var frame = Util.NewRenderer("Frame", transform, Sorting.DecorBack + 5);
                frame.sprite = Art.Solid;
                frame.color = new Color(0.32f, 0.22f, 0.15f);
                frame.transform.localPosition = new Vector3(0f, 1.06f, 0f);
                frame.transform.localScale = new Vector3(
                    (sheetWidth + 0.08f) / 4f, (targetHeight + 0.08f) / 4f, 1f);

                var sheet = Util.NewRenderer("Poster", transform, Sorting.DecorBack + 6);
                sheet.sprite = poster;
                sheet.transform.localPosition = new Vector3(0f, 1.06f, 0f);
                sheet.transform.localScale = new Vector3(scale, scale, 1f);
                sheet.color = new Color(0.90f, 0.86f, 0.80f, 1f);
            }
            else
            {
                // Fallback без афиши: тёмная рамка + пергамент — читается как программка.
                var frame = Util.NewRenderer("Frame", transform, Sorting.DecorBack + 5);
                frame.sprite = Art.Solid;
                frame.color = new Color(0.30f, 0.21f, 0.14f);
                frame.transform.localPosition = new Vector3(0f, 1.06f, 0f);
                frame.transform.localScale = new Vector3(0.180f, 0.300f, 1f);

                var sheet = Util.NewRenderer("Sheet", transform, Sorting.DecorBack + 6);
                sheet.sprite = Art.Solid;
                sheet.color = new Color(0.80f, 0.74f, 0.60f);
                sheet.transform.localPosition = new Vector3(0f, 1.06f, 0f);
                sheet.transform.localScale = new Vector3(0.150f, 0.260f, 1f);
            }

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.2f), new Color(1f, 0.86f, 0.58f), 3.5f, 0.7f);
        }

        /// <summary>
        /// W5: живописная программка posters/playbill_<id>.png для Акта III (ice/corridor/cabinet).
        /// Возвращает "", если для ключа отдельной программки нет (тогда работает прежний PosterFor).
        /// В cabinet.txt нет символа G (Playbill там не создаётся) — путь зарезервирован на будущее.
        /// </summary>
        static string PaintedPosterFor(string key)
        {
            if (string.IsNullOrEmpty(key))
            {
                return "";
            }

            if (key.Contains("ice"))
            {
                return "posters/playbill_ice";
            }

            if (key.Contains("corridor"))
            {
                return "posters/playbill_corridor";
            }

            if (key.Contains("cabinet"))
            {
                return "posters/playbill_cabinet";
            }

            return "";
        }

        /// <summary>Афиша-подложка программки по локации (все картинки уже есть в проекте).</summary>
        static string PosterFor(string key)
        {
            if (string.IsNullOrEmpty(key))
            {
                return "posters/voice";
            }

            if (key.Contains("foyer"))
            {
                return "posters/kris";
            }

            if (key.Contains("opera"))
            {
                return "posters/richter";
            }

            if (key.Contains("circus"))
            {
                return "posters/bonnie";
            }

            if (key.Contains("workshop"))
            {
                return "posters/workshop";
            }

            if (key.Contains("ice"))
            {
                return "posters/intermission";
            }

            return "posters/voice";
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open(titleKey, bodyKey);
            GameAudio.Play(Sfx.Door, 0.4f);
        }
    }
}
