using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// HUD на uGUI + TextMeshPro (ТЗ): сердца-маски, боезапас, выносливость, души,
    /// шкала босса, подсказки, заставка локации, экран смерти и отладочная панель.
    /// Создаётся кодом — сцена по-прежнему содержит только GameBootstrap.
    /// </summary>
    public class Hud : MonoBehaviour
    {
        Camera cam;

        Canvas canvas;
        RectTransform root;

        readonly Image[] hearts = new Image[10];
        readonly float[] punch = new float[10];
        float healPulse;
        int builtHearts = -1;

        readonly Image[] ammo = new Image[4];
        int builtAmmo = -1;
        RectTransform ammoRoot;

        readonly Image[] healIcons = new Image[6];
        int builtHeals = -1;
        RectTransform healRoot;
        int lastSouls = -1;

        RectTransform staminaRoot;
        RectTransform staminaFill;

        TMP_Text soulsText;

        RectTransform promptRoot;
        TMP_Text promptText;
        RectTransform hintRoot;
        TMP_Text hintText;
        TMP_Text popupText;
        TMP_Text titleText;
        RectTransform subtitleRoot;
        TMP_Text subtitleText;
        float subtitleTimer;
        TMP_Text controlsText;
        TMP_Text mapHintText;
        float mapHintTimer = 10f;

        RectTransform bossRoot;
        RectTransform bossFill;
        RectTransform bossPoiseRoot;
        RectTransform bossPoiseFill;
        TMP_Text bossPoiseLabel;
        TMP_Text bossName;

        CanvasGroup deathGroup;
        float deathAlpha;
        Image curtainLeft;
        Image curtainRight;

        TMP_Text debugText;
        bool showDebug;

        string prompt;
        string hint;
        string popup;
        float popupTimer;
        bool dead;
        float deadTimer;
        string title;
        float titleTimer;
        float controlsTimer = 14f;

        TMP_FontAsset font;

        public static Hud Create(Camera cam)
        {
            var go = new GameObject("~Hud");
            var hud = go.AddComponent<Hud>();
            hud.cam = cam;
            hud.Init();
            return hud;
        }

        // ------------------------------------------------------------------ Построение
        void Init()
        {
            try
            {
                font = TMP_Settings.defaultFontAsset;
            }
            catch (System.Exception)
            {
                font = null;
            }

            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 100;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            root = canvasGo.GetComponent<RectTransform>();

            BuildHearts();
            BuildAmmo();
            BuildHeals();
            BuildStamina();
            BuildSouls();
            BuildPrompt();
            BuildHint();
            BuildTexts();
            BuildSubtitle();
            BuildBossBar();
            BuildDeath();
            BuildDebug();

            // Карта зала живёт на собственном Canvas поверх HUD; HUD ей не мешает.
            WorldMap.Create(transform);
        }

        void BuildHearts()
        {
            for (int i = 0; i < hearts.Length; i++)
            {
                Image img = NewImage("Heart" + i, root, Palette.Porcelain);
                RectTransform rt = img.rectTransform;
                rt.anchorMin = new Vector2(0f, 1f);
                rt.anchorMax = new Vector2(0f, 1f);
                rt.pivot = new Vector2(0f, 1f);
                rt.anchoredPosition = new Vector2(24f + i * 58f, -26f);
                rt.sizeDelta = new Vector2(52f, 52f);
                img.preserveAspect = true;
                img.raycastTarget = false;
                img.enabled = false;
                hearts[i] = img;
            }
        }

        void BuildAmmo()
        {
            ammoRoot = NewRect("Ammo", root);
            ammoRoot.anchorMin = new Vector2(0f, 1f);
            ammoRoot.anchorMax = new Vector2(0f, 1f);
            ammoRoot.pivot = new Vector2(0f, 1f);
            ammoRoot.anchoredPosition = new Vector2(26f, -92f);
            ammoRoot.sizeDelta = new Vector2(160f, 22f);

            for (int i = 0; i < ammo.Length; i++)
            {
                Image img = NewImage("Ammo" + i, ammoRoot, Palette.Candle);
                RectTransform rt = img.rectTransform;
                rt.anchorMin = new Vector2(0f, 0.5f);
                rt.anchorMax = new Vector2(0f, 0.5f);
                rt.pivot = new Vector2(0f, 0.5f);
                rt.anchoredPosition = new Vector2(i * 30f, 0f);
                rt.sizeDelta = new Vector2(20f, 20f);
                img.raycastTarget = false;
                img.enabled = false;
                ammo[i] = img;
            }

            ammoRoot.gameObject.SetActive(false);
        }

        void BuildHeals()
        {
            healRoot = NewRect("Heals", root);
            healRoot.anchorMin = new Vector2(0f, 1f);
            healRoot.anchorMax = new Vector2(0f, 1f);
            healRoot.pivot = new Vector2(0f, 1f);
            healRoot.anchoredPosition = new Vector2(26f, -118f);
            healRoot.sizeDelta = new Vector2(180f, 20f);

            for (int i = 0; i < healIcons.Length; i++)
            {
                Image img = NewImage("Heal" + i, healRoot, Palette.Candle);
                RectTransform rt = img.rectTransform;
                rt.anchorMin = new Vector2(0f, 0.5f);
                rt.anchorMax = new Vector2(0f, 0.5f);
                rt.pivot = new Vector2(0f, 0.5f);
                rt.anchoredPosition = new Vector2(i * 26f, 0f);
                rt.sizeDelta = new Vector2(18f, 18f);
                img.preserveAspect = true;
                img.sprite = Art.Get("ui/heart_4");
                img.raycastTarget = false;
                img.enabled = false;
                healIcons[i] = img;
            }

            healRoot.gameObject.SetActive(false);
        }

        void BuildStamina()
        {
            staminaRoot = NewRect("Stamina", root);
            staminaRoot.anchorMin = new Vector2(0f, 1f);
            staminaRoot.anchorMax = new Vector2(0f, 1f);
            staminaRoot.pivot = new Vector2(0f, 1f);
            staminaRoot.anchoredPosition = new Vector2(24f, -148f);
            staminaRoot.sizeDelta = new Vector2(160f, 10f);

            Image back = NewImage("StaminaBack", staminaRoot, Palette.Ink.WithAlpha(0.6f));
            Stretch(back.rectTransform);

            Image fill = NewImage("StaminaFill", staminaRoot, Palette.Amber);
            staminaFill = fill.rectTransform;
            staminaFill.anchorMin = new Vector2(0f, 0f);
            staminaFill.anchorMax = new Vector2(0f, 1f);
            staminaFill.pivot = new Vector2(0f, 0.5f);
            staminaFill.anchoredPosition = Vector2.zero;
            staminaFill.sizeDelta = new Vector2(160f, 0f);

            staminaRoot.gameObject.SetActive(false);
        }

        void BuildSouls()
        {
            soulsText = NewText("Souls", root, 34f, Palette.Candle, TextAlignmentOptions.TopRight);
            RectTransform rt = soulsText.rectTransform;
            rt.anchorMin = new Vector2(1f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-28f, -26f);
            rt.sizeDelta = new Vector2(360f, 48f);
            soulsText.text = "0";
        }

        void BuildPrompt()
        {
            promptRoot = NewRect("Prompt", root);
            promptRoot.anchorMin = new Vector2(0.5f, 0f);
            promptRoot.anchorMax = new Vector2(0.5f, 0f);
            promptRoot.pivot = new Vector2(0.5f, 0f);
            promptRoot.anchoredPosition = new Vector2(0f, 118f);
            promptRoot.sizeDelta = new Vector2(900f, 96f);

            Image plate = NewImage("Plate", promptRoot, Palette.Ink.WithAlpha(0.82f));
            Stretch(plate.rectTransform);

            Sprite frame = Art.Get("ui/frame");
            if (frame != null && frame != Art.Missing)
            {
                plate.sprite = frame;
                plate.type = Image.Type.Sliced;
                plate.color = Palette.Porcelain.WithAlpha(0.92f);
            }

            promptText = NewText("Text", promptRoot, 30f, Palette.Candle, TextAlignmentOptions.Center);
            RectTransform textRt = promptText.rectTransform;
            Stretch(textRt);
            textRt.offsetMin = new Vector2(24f, 8f);
            textRt.offsetMax = new Vector2(-24f, -8f);

            promptRoot.gameObject.SetActive(false);
        }

        void BuildHint()
        {
            hintRoot = NewRect("Hint", root);
            hintRoot.anchorMin = new Vector2(0f, 0f);
            hintRoot.anchorMax = new Vector2(0f, 0f);
            hintRoot.pivot = new Vector2(0f, 0f);
            hintRoot.anchoredPosition = new Vector2(28f, 200f);
            hintRoot.sizeDelta = new Vector2(820f, 78f);

            Image plate = NewImage("Plate", hintRoot, Palette.Ink.WithAlpha(0.62f));
            Stretch(plate.rectTransform);

            hintText = NewText("Text", hintRoot, 24f, Palette.Bone, TextAlignmentOptions.Left);
            RectTransform textRt = hintText.rectTransform;
            Stretch(textRt);
            textRt.offsetMin = new Vector2(18f, 6f);
            textRt.offsetMax = new Vector2(-18f, -6f);

            hintRoot.gameObject.SetActive(false);
        }

        void BuildTexts()
        {
            popupText = NewText("Popup", root, 46f, Palette.Candle, TextAlignmentOptions.Center);
            RectTransform popupRt = popupText.rectTransform;
            popupRt.anchorMin = new Vector2(0.5f, 0.5f);
            popupRt.anchorMax = new Vector2(0.5f, 0.5f);
            popupRt.pivot = new Vector2(0.5f, 0.5f);
            popupRt.anchoredPosition = new Vector2(0f, 220f);
            popupRt.sizeDelta = new Vector2(1400f, 80f);

            titleText = NewText("Title", root, 58f, Palette.Bone, TextAlignmentOptions.Center);
            RectTransform titleRt = titleText.rectTransform;
            titleRt.anchorMin = new Vector2(0.5f, 1f);
            titleRt.anchorMax = new Vector2(0.5f, 1f);
            titleRt.pivot = new Vector2(0.5f, 1f);
            titleRt.anchoredPosition = new Vector2(0f, -150f);
            titleRt.sizeDelta = new Vector2(1500f, 90f);

            controlsText = NewText("Controls", root, 20f, Palette.Bone.WithAlpha(0.75f), TextAlignmentOptions.Bottom);
            RectTransform controlsRt = controlsText.rectTransform;
            controlsRt.anchorMin = new Vector2(0.5f, 0f);
            controlsRt.anchorMax = new Vector2(0.5f, 0f);
            controlsRt.pivot = new Vector2(0.5f, 0f);
            controlsRt.anchoredPosition = new Vector2(0f, 46f);
            controlsRt.sizeDelta = new Vector2(1400f, 40f);

            // Подсказка «M — карта»: только на старте, отдельно от длинной строки управления.
            mapHintText = NewText("MapHint", root, 18f, Palette.Bone.WithAlpha(0.7f), TextAlignmentOptions.BottomRight);
            RectTransform mapRt = mapHintText.rectTransform;
            mapRt.anchorMin = new Vector2(1f, 0f);
            mapRt.anchorMax = new Vector2(1f, 0f);
            mapRt.pivot = new Vector2(1f, 0f);
            mapRt.anchoredPosition = new Vector2(-28f, 46f);
            mapRt.sizeDelta = new Vector2(320f, 26f);
        }

        void BuildSubtitle()
        {
            subtitleRoot = NewRect("Subtitle", root);
            subtitleRoot.anchorMin = new Vector2(0.5f, 0f);
            subtitleRoot.anchorMax = new Vector2(0.5f, 0f);
            subtitleRoot.pivot = new Vector2(0.5f, 0f);
            // Субтитр стоит НАД подсказкой взаимодействия (prompt at y=118, height 96),
            // иначе длинная реплика перекрывает «E — …» у персонажей.
            subtitleRoot.anchoredPosition = new Vector2(0f, 238f);
            subtitleRoot.sizeDelta = new Vector2(1400f, 96f);

            Image plate = NewImage("Plate", subtitleRoot, Palette.Ink.WithAlpha(0.72f));
            Stretch(plate.rectTransform);

            subtitleText = NewText("Text", subtitleRoot, 28f, Palette.Candle, TextAlignmentOptions.Center);
            RectTransform textRt = subtitleText.rectTransform;
            Stretch(textRt);
            textRt.offsetMin = new Vector2(24f, 8f);
            textRt.offsetMax = new Vector2(-24f, -8f);

            subtitleRoot.gameObject.SetActive(false);
        }

        void BuildBossBar()
        {
            bossRoot = NewRect("BossBar", root);
            bossRoot.anchorMin = new Vector2(0.5f, 0f);
            bossRoot.anchorMax = new Vector2(0.5f, 0f);
            bossRoot.pivot = new Vector2(0.5f, 0f);
            bossRoot.anchoredPosition = new Vector2(0f, 44f);
            bossRoot.sizeDelta = new Vector2(920f, 14f);

            Image back = NewImage("Back", bossRoot, Palette.Ink.WithAlpha(0.85f));
            Stretch(back.rectTransform);

            Image fill = NewImage("Fill", bossRoot, Palette.Wine);
            bossFill = fill.rectTransform;
            bossFill.anchorMin = new Vector2(0f, 0f);
            bossFill.anchorMax = new Vector2(0f, 1f);
            bossFill.pivot = new Vector2(0f, 0.5f);
            bossFill.anchoredPosition = Vector2.zero;
            bossFill.sizeDelta = new Vector2(920f, 0f);

            bossName = NewText("Name", root, 26f, Palette.Bone, TextAlignmentOptions.Center);
            RectTransform nameRt = bossName.rectTransform;
            nameRt.anchorMin = new Vector2(0.5f, 0f);
            nameRt.anchorMax = new Vector2(0.5f, 0f);
            nameRt.pivot = new Vector2(0.5f, 0f);
            nameRt.anchoredPosition = new Vector2(0f, 64f);
            nameRt.sizeDelta = new Vector2(900f, 36f);

            // Полоса равновесия — видна только с реликвией-моноклем.
            bossPoiseRoot = NewRect("BossPoise", root);
            bossPoiseRoot.anchorMin = new Vector2(0.5f, 0f);
            bossPoiseRoot.anchorMax = new Vector2(0.5f, 0f);
            bossPoiseRoot.pivot = new Vector2(0.5f, 0f);
            bossPoiseRoot.anchoredPosition = new Vector2(0f, 23f);
            bossPoiseRoot.sizeDelta = new Vector2(920f, 9f);

            Image poiseBack = NewImage("Back", bossPoiseRoot, Palette.Ink.WithAlpha(0.9f));
            Stretch(poiseBack.rectTransform);

            Image poiseFill = NewImage("Fill", bossPoiseRoot, new Color(1f, 0.84f, 0.46f));
            bossPoiseFill = poiseFill.rectTransform;
            bossPoiseFill.anchorMin = new Vector2(0f, 0f);
            bossPoiseFill.anchorMax = new Vector2(0f, 1f);
            bossPoiseFill.pivot = new Vector2(0f, 0.5f);
            bossPoiseFill.anchoredPosition = Vector2.zero;
            bossPoiseFill.sizeDelta = new Vector2(920f, 0f);

            bossPoiseLabel = NewText("PoiseLabel", root, 15f, Palette.Gold, TextAlignmentOptions.Right);
            RectTransform poiseLabelRt = bossPoiseLabel.rectTransform;
            poiseLabelRt.anchorMin = new Vector2(0.5f, 0f);
            poiseLabelRt.anchorMax = new Vector2(0.5f, 0f);
            poiseLabelRt.pivot = new Vector2(0.5f, 0f);
            poiseLabelRt.anchoredPosition = new Vector2(0f, 35f);
            poiseLabelRt.sizeDelta = new Vector2(920f, 20f);
            bossPoiseLabel.text = L.T("boss.poise");

            bossPoiseRoot.gameObject.SetActive(false);
            bossPoiseLabel.gameObject.SetActive(false);

            bossRoot.gameObject.SetActive(false);
            bossName.gameObject.SetActive(false);
        }

        void BuildDeath()
        {
            RectTransform deathRoot = NewRect("Death", root);
            Stretch(deathRoot);
            deathGroup = deathRoot.gameObject.AddComponent<CanvasGroup>();
            deathGroup.alpha = 0f;
            deathGroup.blocksRaycasts = false;
            deathRoot.gameObject.SetActive(false);

            Image black = NewImage("Black", deathRoot, new Color(0f, 0f, 0f, 0.55f));
            Stretch(black.rectTransform);

            // Театральный занавес: две половины выезжают с боков, пока герой падает.
            curtainLeft = NewImage("CurtainL", deathRoot, new Color(0.32f, 0.12f, 0.16f, 0.96f));
            curtainLeft.sprite = Art.Get("env/curtain", P.Base);
            curtainLeft.type = Image.Type.Tiled;
            RectTransform cl = curtainLeft.rectTransform;
            cl.anchorMin = new Vector2(0f, 0f);
            cl.anchorMax = new Vector2(0.55f, 1f);
            cl.offsetMin = new Vector2(-1000f, 0f);
            cl.offsetMax = new Vector2(0f, 0f);

            curtainRight = NewImage("CurtainR", deathRoot, new Color(0.32f, 0.12f, 0.16f, 0.96f));
            curtainRight.sprite = Art.Get("env/curtain", P.Base);
            curtainRight.type = Image.Type.Tiled;
            RectTransform cr = curtainRight.rectTransform;
            cr.anchorMin = new Vector2(0.45f, 0f);
            cr.anchorMax = new Vector2(1f, 1f);
            cr.offsetMin = new Vector2(0f, 0f);
            cr.offsetMax = new Vector2(1000f, 0f);

            TMP_Text deathTitle = NewText("DeathTitle", deathRoot, 64f, new Color(0.86f, 0.24f, 0.2f), TextAlignmentOptions.Center);
            RectTransform dt = deathTitle.rectTransform;
            dt.anchorMin = new Vector2(0.5f, 0.5f);
            dt.anchorMax = new Vector2(0.5f, 0.5f);
            dt.pivot = new Vector2(0.5f, 0.5f);
            dt.anchoredPosition = new Vector2(0f, 80f);
            dt.sizeDelta = new Vector2(1400f, 100f);
            deathTitle.text = L.T("death.title");

            TMP_Text deathHint = NewText("DeathHint", deathRoot, 26f, new Color(0.8f, 0.75f, 0.7f), TextAlignmentOptions.Center);
            RectTransform dh = deathHint.rectTransform;
            dh.anchorMin = new Vector2(0.5f, 0.5f);
            dh.anchorMax = new Vector2(0.5f, 0.5f);
            dh.pivot = new Vector2(0.5f, 0.5f);
            dh.anchoredPosition = new Vector2(0f, 10f);
            dh.sizeDelta = new Vector2(1200f, 60f);
            deathHint.text = L.T("death.hint");
        }

        void BuildDebug()
        {
            debugText = NewText("Debug", root, 18f, Palette.Bone.WithAlpha(0.85f), TextAlignmentOptions.TopLeft);
            RectTransform rt = debugText.rectTransform;
            rt.anchorMin = new Vector2(0f, 1f);
            rt.anchorMax = new Vector2(0f, 1f);
            rt.pivot = new Vector2(0f, 1f);
            rt.anchoredPosition = new Vector2(26f, -146f);
            rt.sizeDelta = new Vector2(1300f, 28f);
            debugText.gameObject.SetActive(false);
        }

        // ------------------------------------------------------------------ Хелперы
        static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rt = go.GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            return rt;
        }

        Image NewImage(string name, Transform parent, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            var rt = go.GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var img = go.GetComponent<Image>();
            img.color = color;
            img.sprite = Art.Solid;
            return img;
        }

        TMP_Text NewText(string name, Transform parent, float size, Color color, TextAlignmentOptions align)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var text = go.AddComponent<TextMeshProUGUI>();
            if (font != null)
            {
                text.font = font;
            }

            text.fontSize = size;
            text.color = color;
            text.alignment = align;
            text.raycastTarget = false;
            text.alignment = align;
            return text;
        }

        static void Stretch(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        // ------------------------------------------------------------------ Публичные вызовы
        public void SetPrompt(string text)
        {
            prompt = text;
            if (promptRoot != null)
            {
                promptRoot.gameObject.SetActive(!string.IsNullOrEmpty(text));
            }

            if (promptText != null)
            {
                promptText.text = text;
            }
        }

        public void SetHint(string text)
        {
            hint = text;
            if (hintRoot != null)
            {
                hintRoot.gameObject.SetActive(!string.IsNullOrEmpty(text));
            }

            if (hintText != null)
            {
                hintText.text = text;
            }
        }

        public void Popup(string key)
        {
            popup = L.T(key);
            popupTimer = 1.5f;
        }

        public void ShowDeath()
        {
            dead = true;
            deadTimer = 0f;
        }

        public void HideDeath()
        {
            dead = false;
            deathTimerReset();
        }

        void deathTimerReset()
        {
            deadTimer = 0f;
            if (deathGroup != null)
            {
                deathGroup.alpha = 0f;
                deathGroup.gameObject.SetActive(false);
            }
        }

        public void ShowTitle(string key)
        {
            title = L.T(key);
            titleTimer = 3f;
        }

        public void OnPlayerDamaged()
        {
            int index = Mathf.Clamp(GameSession.Pips / GameSession.PipsPerHeart, 0, hearts.Length - 1);
            punch[index] = 0.55f;
            Vfx.Flash(Palette.Wine, 0.35f);
        }

        /// <summary>Анимация пополнения здоровья: сердечки подпрыгивают и вспыхивают тёплым.</summary>
        public void PlayHealFx()
        {
            healPulse = 1f;
        }

        // Обновление данных механик (вызывается из PlayerController/боссов по мере готовности).
        public void SetAmmo(int current, int max)
        {
            if (ammoRoot == null)
            {
                return;
            }

            int clampedMax = Mathf.Clamp(max, 0, ammo.Length);
            if (builtAmmo != clampedMax)
            {
                builtAmmo = clampedMax;
                for (int i = 0; i < ammo.Length; i++)
                {
                    if (ammo[i] != null)
                    {
                        ammo[i].enabled = i < clampedMax;
                    }
                }
            }

            ammoRoot.gameObject.SetActive(clampedMax > 0);
            for (int i = 0; i < clampedMax; i++)
            {
                if (ammo[i] != null)
                {
                    ammo[i].color = i < current ? Palette.Candle : Palette.Ink.WithAlpha(0.85f);
                }
            }
        }

        public void SetStamina(float normalized)
        {
            if (staminaRoot == null)
            {
                return;
            }

            staminaRoot.gameObject.SetActive(true);
            float value = Mathf.Clamp01(normalized);
            Vector2 size = staminaFill.sizeDelta;
            size.x = staminaRoot.sizeDelta.x * value;
            staminaFill.sizeDelta = size;
        }

        public void SetHeals(int current, int max)
        {
            if (healRoot == null)
            {
                return;
            }

            int clampedMax = Mathf.Clamp(max, 0, healIcons.Length);
            if (builtHeals != clampedMax)
            {
                builtHeals = clampedMax;
                for (int i = 0; i < healIcons.Length; i++)
                {
                    if (healIcons[i] != null)
                    {
                        healIcons[i].enabled = i < clampedMax;
                    }
                }
            }

            healRoot.gameObject.SetActive(clampedMax > 0);
            for (int i = 0; i < clampedMax; i++)
            {
                if (healIcons[i] != null)
                {
                    healIcons[i].color = i < current ? Palette.Candle : Palette.Ink.WithAlpha(0.85f);
                }
            }
        }

        public void SetSouls(int amount)
        {
            if (soulsText != null)
            {
                if (lastSouls == amount)
                {
                    return;
                }

                lastSouls = amount;
                soulsText.text = amount.ToString();
            }
        }

        /// <summary>Реплика кат-сцены внизу экрана (с раскадровкой).</summary>
        public void ShowSubtitle(string key, float seconds = 3f)
        {
            if (subtitleRoot == null)
            {
                return;
            }

            subtitleText.text = L.T(key);
            subtitleTimer = Mathf.Max(0.2f, seconds);
            subtitleRoot.gameObject.SetActive(true);
        }

        public void HideSubtitle()
        {
            subtitleTimer = 0f;
            if (subtitleRoot != null)
            {
                subtitleRoot.gameObject.SetActive(false);
            }
        }

        public void ShowBossBar(string nameKey)
        {
            if (bossRoot != null)
            {
                bossRoot.gameObject.SetActive(true);
                bossName.gameObject.SetActive(true);
                bossName.text = L.T(nameKey);
            }
        }

        /// <summary>Показать полосу равновесия (доступно после реликвии-монокля).</summary>
        public void ShowBossPoise()
        {
            if (bossPoiseRoot != null)
            {
                bossPoiseRoot.gameObject.SetActive(true);
            }

            if (bossPoiseLabel != null)
            {
                bossPoiseLabel.gameObject.SetActive(true);
            }
        }

        public void SetBossPoise(float normalized)
        {
            if (bossPoiseFill == null || bossPoiseRoot == null)
            {
                return;
            }

            Vector2 size = bossPoiseFill.sizeDelta;
            size.x = bossPoiseRoot.sizeDelta.x * Mathf.Clamp01(normalized);
            bossPoiseFill.sizeDelta = size;
        }

        public void SetBossBar(float normalized)
        {
            if (bossFill == null)
            {
                return;
            }

            Vector2 size = bossFill.sizeDelta;
            size.x = bossRoot.sizeDelta.x * Mathf.Clamp01(normalized);
            bossFill.sizeDelta = size;
        }

        public void HideBossBar()
        {
            if (bossRoot != null)
            {
                bossRoot.gameObject.SetActive(false);
                bossName.gameObject.SetActive(false);
            }

            if (bossPoiseRoot != null)
            {
                bossPoiseRoot.gameObject.SetActive(false);
            }

            if (bossPoiseLabel != null)
            {
                bossPoiseLabel.gameObject.SetActive(false);
            }
        }

        // ------------------------------------------------------------------ Обновление
        void Update()
        {
            if (cam == null)
            {
                return;
            }

            float dt = Time.unscaledDeltaTime;
            if (popupTimer > 0f)
            {
                popupTimer -= dt;
            }

            if (titleTimer > 0f)
            {
                titleTimer -= dt;
            }

            if (controlsTimer > 0f)
            {
                controlsTimer -= dt;
            }

            if (mapHintTimer > 0f)
            {
                mapHintTimer -= dt;
            }

            if (subtitleTimer > 0f)
            {
                subtitleTimer -= dt;
                if (subtitleText != null)
                {
                    Color c = Palette.Candle;
                    c.a = Mathf.Clamp01(subtitleTimer / 0.35f);
                    subtitleText.color = c;
                }

                if (subtitleTimer <= 0f && subtitleRoot != null)
                {
                    subtitleRoot.gameObject.SetActive(false);
                }
            }

            if (healPulse > 0f)
            {
                healPulse = Mathf.MoveTowards(healPulse, 0f, dt * 1.5f);
            }

            if (dead)
            {
                deadTimer += dt;
                deathAlpha = Mathf.Clamp01((deadTimer - 0.5f) / 1.1f);
            }

            UpdateDeathCurtains();

            if (GameInput.DebugPressed)
            {
                showDebug = !showDebug;
                debugText.gameObject.SetActive(showDebug);
            }

            if (GameInput.LanguagePressed)
            {
                L.Toggle();
            }

            UpdateHearts();
            UpdateOverlays();
            UpdateDeath();
            UpdateDebug();
        }

        void UpdateDeathCurtains()
        {
            if (curtainLeft == null || curtainRight == null)
            {
                return;
            }

            if (!dead)
            {
                RectTransform cl0 = curtainLeft.rectTransform;
                cl0.offsetMin = new Vector2(-1000f, 0f);
                RectTransform cr0 = curtainRight.rectTransform;
                cr0.offsetMax = new Vector2(1000f, 0f);
                return;
            }

            float k = deathAlpha;
            RectTransform cl = curtainLeft.rectTransform;
            cl.offsetMin = new Vector2(Mathf.Lerp(-1000f, 0f, k), 0f);
            RectTransform cr = curtainRight.rectTransform;
            cr.offsetMax = new Vector2(Mathf.Lerp(1000f, 0f, k), 0f);
        }

        void UpdateHearts()
        {
            int max = Mathf.Clamp(GameSession.MaxHearts, 1, hearts.Length);
            if (builtHearts != max)
            {
                builtHearts = max;
                for (int i = 0; i < hearts.Length; i++)
                {
                    if (hearts[i] != null)
                    {
                        hearts[i].enabled = i < max;
                    }
                }
            }

            for (int i = 0; i < max; i++)
            {
                Image heart = hearts[i];
                if (heart == null)
                {
                    continue;
                }

                punch[i] = Mathf.MoveTowards(punch[i], 0f, Time.unscaledDeltaTime * 3.2f);
                int pips = Mathf.Clamp(GameSession.Pips - i * GameSession.PipsPerHeart, 0, GameSession.PipsPerHeart);
                heart.sprite = Art.Get("ui/heart_" + pips);

                float wave = healPulse * (1f + i * 0.08f);
                Color heartColor = Color.white;
                if (wave > 0.001f)
                {
                    heartColor = Color.Lerp(Color.white, new Color(1f, 0.9f, 0.62f), Mathf.Clamp01(wave));
                }

                heart.color = heartColor;
                float scale = 1f + punch[i] * 0.45f + wave * 0.22f;
                heart.rectTransform.localScale = new Vector3(scale, scale, 1f);
                heart.rectTransform.localRotation = Quaternion.Euler(0f, 0f, punch[i] * -12f);
            }
        }

        void UpdateOverlays()
        {
            Color popupColor = Palette.Candle;
            if (popupText != null)
            {
                bool visible = popupTimer > 0f && !string.IsNullOrEmpty(popup);
                popupText.text = visible ? popup : string.Empty;
                popupColor.a = Mathf.Clamp01(popupTimer / 0.5f);
                popupText.color = popupColor;
            }

            if (titleText != null)
            {
                bool visible = !string.IsNullOrEmpty(title) && titleTimer > 0f;
                titleText.text = visible ? title : string.Empty;
                Color c = Palette.Bone;
                c.a = Mathf.Clamp01(titleTimer / 1.2f);
                titleText.color = c;
            }

            if (controlsText != null)
            {
                bool visible = controlsTimer > 0f;
                controlsText.text = visible ? L.T("ui.controls") : string.Empty;
                Color c = Palette.Bone.WithAlpha(0.75f);
                c.a = Mathf.Clamp01(controlsTimer / 2f) * 0.75f;
                controlsText.color = c;
            }

            if (mapHintText != null)
            {
                mapHintText.text = L.T("map.hint.open");
                Color mapColor = Palette.Bone.WithAlpha(0.7f);
                mapColor.a = Mathf.Clamp01(mapHintTimer / 1.5f) * 0.7f;
                mapHintText.color = mapColor;
            }
        }

        void UpdateDeath()
        {
            if (deathGroup == null)
            {
                return;
            }

            bool visible = dead && deadAlpha() > 0f;
            if (deathGroup.gameObject.activeSelf != visible)
            {
                deathGroup.gameObject.SetActive(visible);
            }

            if (visible)
            {
                deathGroup.alpha = deadAlpha();
            }
        }

        float deadAlpha()
        {
            return deathAlpha;
        }

        void UpdateDebug()
        {
            if (!showDebug || debugText == null)
            {
                return;
            }

            PlayerController p = Game.Player;
            debugText.text = string.Format(
                "FPS {0:0} | state {1} | vel {2:0.0},{3:0.0} | hearts {4}/{5} | lvl {6} | enemies {7}",
                1f / Mathf.Max(0.0001f, Time.unscaledDeltaTime),
                p != null ? p.State.ToString() : "-",
                p != null ? p.Velocity.x : 0f,
                p != null ? p.Velocity.y : 0f,
                GameSession.Pips,
                GameSession.MaxPips,
                GameSession.CurrentLevel,
                Game.Level != null ? Game.Level.Enemies.Count : 0);
        }
    }
}
