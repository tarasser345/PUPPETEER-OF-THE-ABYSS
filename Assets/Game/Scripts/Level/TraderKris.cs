using TMPro;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Кристиан после победы: сидит за стойкой регистрации в Фойе, говорит и торгует.
    /// Появляется только если босс повержен (флаг в сохранении).
    /// </summary>
    public class TraderKris : MonoBehaviour, IInteractable
    {
        public static TraderKris Current { get; private set; }

        public string PromptKey
        {
            get { return "interact.talk"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public static TraderKris Create(Transform parent, Vector2 floor)
        {
            var go = new GameObject("Trader_Kris");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2.2f, 2.6f);
            col.offset = new Vector2(0f, 1.3f);

            var trader = go.AddComponent<TraderKris>();
            trader.Build();
            Current = trader;
            return trader;
        }

        void Build()
        {
            BuildReceptionCorner();

            if (!fullReception)
            {
                var sr = Util.NewRenderer("Sprite", transform, Sorting.Enemy);
                sr.sprite = Art.Get("npc/christian_sitting", P.Base);
                sr.color = new Color(0.98f, 0.95f, 0.92f);
                sr.transform.localPosition = Vector3.zero;
                if (paintedReceptionV2)
                {
                    sr.transform.localScale = new Vector3(1.8f, 1.8f, 1f);
                    sr.transform.localPosition = new Vector3(0f, 0.05f, 0f);
                }
            }

            LightingRig.CreatePoint(transform, new Vector2(0f, 1.6f), new Color(1f, 0.86f, 0.6f), 5.5f, 1.2f);
        }

        bool paintedReceptionV2;
        bool fullReception;
        const float ReceptionPpu = 170.6667f;
        const float ReceptionBgY = 0.5f;

        /// <summary>
        /// «Прикольный» уголок за стойкой: painted-стена с афишами и диковинками,
        /// висящие маски, граммофон, книги, чайник и кот.
        /// </summary>
        void BuildReceptionCorner()
        {
            // Цельная живописная сцена ресепшна (Кристиан за стойкой, три пустые рамы, полки).
            // Phase 4: сначала берём мягкую арочную «нишу» (reception_alcove) — она затемнена
            // под Фойе, срезана аркой и утоплена тенью, чтобы не читаться вклеенным прямоугольником.
            // Если файла нет — прежний reception_full (fallback без изменений).
            Sprite full = Art.Get("env/reception_alcove", P.Base, ReceptionPpu);
            if (full == Art.Missing)
            {
                full = Art.Get("env/reception_full", P.Base, ReceptionPpu);
            }
            if (full != Art.Missing)
            {
                fullReception = true;
                var fullSr = Util.NewRenderer("ReceptionFull", transform, Sorting.DecorBack);
                fullSr.sprite = full;
                fullSr.transform.localPosition = new Vector3(-0.1f, ReceptionBgY, 0f);
                fullSr.color = Color.white;
                return;
            }

            // Новый живописный уголок: фон 12×6 юнитов + отдельная передняя стойка (И-редизайн).
            // Пока файлов нет — используется старая процедурная версия без изменений.
            Sprite receptionBack = Art.Get("env/reception_back", P.Base, ReceptionPpu);
            paintedReceptionV2 = receptionBack != Art.Missing;
            if (paintedReceptionV2)
            {
                var wall = Util.NewRenderer("ReceptionWallV2", transform, Sorting.DecorBack);
                wall.sprite = receptionBack;
                wall.transform.localPosition = new Vector3(-0.1f, ReceptionBgY, 0f);
                wall.color = Color.white;
                BuildReceptionForeground();
            }
            else
            {
                var wall = Util.NewRenderer("ReceptionWall", transform, Sorting.DecorBack);
                wall.sprite = Art.Get("env/painted_reception", P.Base, 128f);
                wall.transform.localPosition = new Vector3(-0.1f, 0f, 0f);
                wall.color = new Color(0.95f, 0.92f, 0.95f);

                AddProp("MaskBoss", "player/head_boss", new Vector3(-2.35f, 3.15f, 0f), 0.34f,
                    new Color(0.95f, 0.88f, 0.8f), Sorting.DecorBack + 1);
                AddProp("MaskStaff", "player/head_staff", new Vector3(1.95f, 3.3f, 0f), 0.32f,
                    new Color(0.85f, 0.8f, 0.72f), Sorting.DecorBack + 1);
            }

            // Афиши павших боссов: имя вывешивается, когда босс побеждён.
            if (paintedReceptionV2)
            {
                AddPosterLabel(-0.99f, 2.3f, "kris.name.christian", GameSession.BossDefeated);
                AddPosterLabel(0.54f, 2.3f, "kris.name.richter", GameSession.RichterDefeated);
                AddPosterLabel(1.92f, 2.3f, "kris.name.bonnie", GameSession.BonnieDefeated);
            }
            else
            {
                AddPosterLabel(-1.95f, 2.25f, "kris.name.christian", GameSession.BossDefeated);
                AddPosterLabel(0.15f, 2.25f, "kris.name.richter", GameSession.RichterDefeated);
                AddPosterLabel(2.7f, 2.25f, "kris.name.bonnie", GameSession.BonnieDefeated);
            }

            if (paintedReceptionV2)
            {
                BuildReceptionPosters();
            }

            if (!paintedReceptionV2)
            {
                BuildReceptionPrimitives();
            }

            var signGo = new GameObject("Sign");
            signGo.transform.SetParent(transform, false);
            signGo.transform.localPosition = paintedReceptionV2
                ? new Vector3(0.28f, 5.33f, 0f)
                : new Vector3(0f, 4.25f, 0f);
            var sign = signGo.AddComponent<TextMeshPro>();
            try
            {
                sign.font = TMP_Settings.defaultFontAsset;
            }
            catch (System.Exception)
            {
                // Шрифт TMP по умолчанию.
            }

            sign.text = L.T("kris.sign");
            sign.fontSize = paintedReceptionV2 ? 0.5f : 2.6f;
            sign.color = new Color(1f, 0.84f, 0.52f);
            sign.alignment = TextAlignmentOptions.Center;
            sign.rectTransform.sizeDelta = paintedReceptionV2 ? new Vector2(2.6f, 0.9f) : new Vector2(8f, 0.8f);
            if (paintedReceptionV2)
            {
                sign.enableAutoSizing = true;
                sign.fontSizeMin = 0.3f;
                sign.fontSizeMax = 0.75f;
                sign.rectTransform.sizeDelta = new Vector2(2.6f, 0.9f);
            }
            MeshRenderer mesh = sign.GetComponent<MeshRenderer>();
            if (mesh != null)
            {
                mesh.sortingOrder = Sorting.DecorBack + 6;
            }

            // Полка трофеев: витрина прогресса (И6). Спрайты — от агента-художника, есть fallback.
            BuildTrophyShelf();

            // Обложка «Книги зала» на стойке после твиста/побед (И6.2).
            if (GameSession.PuppeteerRevealed || GameSession.BonnieDefeated)
            {
                if (paintedReceptionV2)
                {
                    AddTrophy("BookCover", "trophies/book_cover", new Vector3(-3.5f, 2.4f, 0f), 0.4f,
                        "book.title", Sorting.DecorBack + 4);
                }
                else
                {
                    AddTrophy("BookCover", "trophies/book_cover", new Vector3(-1.35f, 1.45f, 0f), 0.55f,
                        "book.title");
                }
            }
        }

        /// <summary>Настоящие афиши павших боссов в пустых рамах живописного фона.</summary>
        void BuildReceptionPosters()
        {
            // Phase 6 «Режиссёрские правки»: на ресепшне афиши павших боссов тоже получают
            // красный штамп «СНЯТО С РЕПЕРТУАРА» (kris-афиша есть только здесь, не на PosterWall).
            AddReceptionPoster(-0.99f, 3.55f, "posters/kris_torn", GameSession.BossDefeated);
            AddReceptionPoster(0.54f, 3.55f, "posters/richter", GameSession.RichterDefeated);
            AddReceptionPoster(1.92f, 3.55f, "posters/bonnie", GameSession.BonnieDefeated);
        }

        void AddReceptionStamp(float x, float y)
        {
            Sprite stamp = Art.Get("trophies/stamp_removed", P.Center);
            if (stamp == Art.Missing)
            {
                return;
            }

            var sr = Util.NewRenderer("PosterStamp", transform, Sorting.DecorBack + 3);
            sr.sprite = stamp;
            sr.color = new Color(1f, 1f, 1f, 0.93f);
            sr.transform.localPosition = new Vector3(x + 0.04f, y + 0.08f, 0f);
            sr.transform.localScale = new Vector3(0.46f, 0.46f, 1f);
            sr.transform.localRotation = Quaternion.Euler(0f, 0f, -7f);
        }

        void AddReceptionPoster(float x, float y, string path, bool show)
        {
            if (!show)
            {
                return;
            }

            Sprite poster = Art.Get(path, P.Center);
            if (poster == Art.Missing)
            {
                return;
            }

            var sr = Util.NewRenderer("Poster", transform, Sorting.DecorBack + 2);
            sr.sprite = poster;
            sr.color = new Color(0.92f, 0.88f, 0.8f, 0.98f);
            sr.transform.localPosition = new Vector3(x, y, 0f);
            sr.transform.localScale = new Vector3(0.37f, 0.37f, 1f);
            AddReceptionStamp(x, y);
        }

        /// <summary>Старые процедурные диковинки — только пока нет живописного арта.</summary>
        void BuildReceptionPrimitives()
        {
            AddSolid("GramophoneBase", new Vector3(0.55f, 1.18f, 0f), new Vector2(0.42f, 0.26f),
                new Color(0.32f, 0.2f, 0.14f), Sorting.Enemy - 2);
            var horn = Util.NewRenderer("GramophoneHorn", transform, Sorting.Enemy - 1);
            horn.sprite = Art.Get("fx/ring");
            horn.transform.localPosition = new Vector3(0.55f, 1.48f, 0f);
            horn.transform.localScale = new Vector3(0.55f, 0.55f, 1f);
            horn.color = new Color(0.95f, 0.78f, 0.42f, 0.95f);

            AddSolid("BookA", new Vector3(-0.6f, 1.13f, 0f), new Vector2(0.46f, 0.09f),
                new Color(0.55f, 0.22f, 0.3f), Sorting.Enemy - 2);
            AddSolid("BookB", new Vector3(-0.62f, 1.21f, 0f), new Vector2(0.4f, 0.08f),
                new Color(0.3f, 0.36f, 0.45f), Sorting.Enemy - 2);
            AddSolid("BookC", new Vector3(-0.58f, 1.29f, 0f), new Vector2(0.34f, 0.07f),
                new Color(0.72f, 0.6f, 0.3f), Sorting.Enemy - 2);
            AddProp("Teapot", "env/lantern", new Vector3(0.18f, 1.1f, 0f), 0.28f,
                new Color(0.55f, 0.72f, 0.68f), Sorting.Enemy - 1);

            AddSolid("CatBody", new Vector3(1.15f, 1.12f, 0f), new Vector2(0.44f, 0.3f),
                new Color(0.1f, 0.09f, 0.11f), Sorting.Enemy - 1);
            AddSolid("CatHead", new Vector3(1.25f, 1.32f, 0f), new Vector2(0.22f, 0.2f),
                new Color(0.1f, 0.09f, 0.11f), Sorting.Enemy - 1);
            AddSolid("CatEarL", new Vector3(1.19f, 1.45f, 0f), new Vector2(0.05f, 0.1f),
                new Color(0.1f, 0.09f, 0.11f), Sorting.Enemy - 1);
            AddSolid("CatEarR", new Vector3(1.31f, 1.45f, 0f), new Vector2(0.05f, 0.1f),
                new Color(0.1f, 0.09f, 0.11f), Sorting.Enemy - 1);
        }

        /// <summary>Передняя стойка нового уголка: перекрывает низ Кристиана (окклюзия).</summary>
        void BuildReceptionForeground()
        {
            Sprite desk = Art.Get("env/reception_desk", P.Base, ReceptionPpu);
            if (desk == Art.Missing)
            {
                return;
            }

            var sr = Util.NewRenderer("ReceptionDeskV2", transform, Sorting.Enemy + 1);
            sr.sprite = desk;
            sr.color = Color.white;
            sr.transform.localPosition = new Vector3(-0.1f, 0f, 0f);
        }

        void BuildTrophyShelf()
        {
            if (paintedReceptionV2)
            {
                BuildTrophyShelfV2();
                return;
            }

            if (GameSession.Box13Found)
            {
                AddTrophy("TrophyBox13", "trophies/trophy_box13", new Vector3(-2.75f, 1.5f, 0f), 0.5f,
                    "playbill.box13.title");
            }

            if (GameSession.OperaSecretFound)
            {
                AddTrophy("TrophyScore", "trophies/trophy_score", new Vector3(-2.1f, 1.55f, 0f), 0.6f,
                    "trophy.score.title");
            }

            if (GameSession.CircusSecretFound)
            {
                AddTrophy("TrophyTicket", "trophies/trophy_ticket", new Vector3(2.55f, 1.55f, 0f), 0.58f,
                    "trophy.ticket.title");
            }

            if (GameSession.ShadowDefeated)
            {
                AddTrophy("TrophyCandle", "trophies/trophy_candle", new Vector3(3.1f, 1.5f, 0f), 0.55f,
                    "boss.shadow");
            }
        }

        /// <summary>Витрина трофеев на полках живописного фона (по бокам от стойки).</summary>
        void BuildTrophyShelfV2()
        {
            int order = Sorting.DecorBack + 3;
            if (GameSession.Box13Found)
            {
                AddTrophy("TrophyBox13", "trophies/trophy_box13", new Vector3(-3.85f, 2.15f, 0f), 0.38f,
                    "playbill.box13.title", order);
            }

            if (GameSession.OperaSecretFound)
            {
                AddTrophy("TrophyScore", "trophies/trophy_score", new Vector3(-3.15f, 2.1f, 0f), 0.44f,
                    "trophy.score.title", order);
            }

            if (GameSession.CircusSecretFound)
            {
                AddTrophy("TrophyTicket", "trophies/trophy_ticket", new Vector3(3.15f, 2.2f, 0f), 0.42f,
                    "trophy.ticket.title", order);
            }

            if (GameSession.ShadowDefeated)
            {
                AddTrophy("TrophyCandle", "trophies/trophy_candle", new Vector3(3.85f, 2.15f, 0f), 0.4f,
                    "boss.shadow", order);
            }
        }

        void AddTrophy(string name, string spritePath, Vector3 localPos, float scale, string labelKey,
            int order = Sorting.Enemy - 1)
        {
            var sr = Util.NewRenderer(name, transform, order);
            sr.sprite = Art.Get(spritePath, P.Center);
            if (sr.sprite == Art.Missing)
            {
                sr.sprite = Art.Solid;
                sr.transform.localScale = new Vector3(0.18f, 0.22f, 1f);
                sr.color = new Color(0.82f, 0.68f, 0.38f, 0.95f);
            }
            else
            {
                sr.transform.localScale = new Vector3(scale, scale, 1f);
            }

            sr.transform.localPosition = localPos;

            var labelGo = new GameObject("TrophyLabel_" + name);
            labelGo.transform.SetParent(transform, false);
            labelGo.transform.localPosition = localPos + new Vector3(0f, -0.42f, 0f);
            var text = labelGo.AddComponent<TextMeshPro>();
            try
            {
                text.font = TMP_Settings.defaultFontAsset;
            }
            catch (System.Exception)
            {
                // Шрифт TMP по умолчанию.
            }

            text.text = L.T(labelKey);
            text.fontSize = 0.9f;
            text.color = new Color(0.9f, 0.82f, 0.64f, 0.9f);
            text.alignment = TextAlignmentOptions.Center;
            text.rectTransform.sizeDelta = new Vector2(2.4f, 0.4f);
            MeshRenderer mesh = text.GetComponent<MeshRenderer>();
            if (mesh != null)
            {
                mesh.sortingOrder = order + 3;
            }
        }

        void AddProp(string name, string spritePath, Vector3 localPos, float scale, Color color, int order)
        {
            var sr = Util.NewRenderer(name, transform, order);
            sr.sprite = Art.Get(spritePath, P.Center);
            sr.transform.localPosition = localPos;
            sr.transform.localScale = new Vector3(scale, scale, 1f);
            sr.color = color;
        }

        void AddPosterLabel(float x, float y, string nameKey, bool defeated, int order = Sorting.DecorBack + 6)
        {
            if (!defeated)
            {
                return;
            }

            var go = new GameObject("Poster_" + nameKey);
            go.transform.SetParent(transform, false);
            go.transform.localPosition = new Vector3(x, y, 0f);
            var text = go.AddComponent<TextMeshPro>();
            try
            {
                text.font = TMP_Settings.defaultFontAsset;
            }
            catch (System.Exception)
            {
                // Шрифт TMP по умолчанию.
            }

            text.text = L.T(nameKey) + L.T("kris.poster_fallen");
            text.fontSize = 0.85f;
            text.color = new Color(0.95f, 0.82f, 0.55f, 0.92f);
            text.alignment = TextAlignmentOptions.Center;
            text.rectTransform.sizeDelta = new Vector2(1.7f, 0.35f);
            MeshRenderer mesh = text.GetComponent<MeshRenderer>();
            if (mesh != null)
            {
                mesh.sortingOrder = order;
            }
        }

        void AddSolid(string name, Vector3 localPos, Vector2 size, Color color, int order)
        {
            var sr = Util.NewRenderer(name, transform, order);
            sr.sprite = Art.Solid;
            sr.transform.localPosition = localPos;
            sr.transform.localScale = new Vector3(size.x / 4f, size.y / 4f, 1f);
            sr.color = color;
        }

        public bool CanInteract(PlayerController player)
        {
            return true;
        }

        public void Interact(PlayerController player)
        {
            KrisMenu menu = KrisMenu.Instance != null ? KrisMenu.Instance : KrisMenu.Create();
            menu.Open();
            GameAudio.Play(Sfx.Door, 0.5f);
        }

        void OnDestroy()
        {
            if (Current == this)
            {
                Current = null;
            }
        }
    }
}
