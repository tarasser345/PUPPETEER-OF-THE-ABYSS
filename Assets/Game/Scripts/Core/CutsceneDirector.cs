using System;
using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Кат-сцены (ГДД): кинематографичные чёрные рамки сверху/снизу, фокус камеры на боссе
    /// и блокировка управления на время сцены. Используется для входа к боссу и победы.
    /// </summary>
    public class CutsceneDirector : MonoBehaviour
    {
        public static CutsceneDirector Instance { get; private set; }

        public static bool IsPlaying
        {
            get { return Instance != null && Instance.playing; }
        }

        bool playing;
        RectTransform topBar;
        RectTransform bottomBar;
        Image topImage;
        Image bottomImage;
        float barTarget;
        float barValue;

        const float BarHeight = 92f;

        CanvasGroup endCard;
        TextMeshProUGUI endTitle;
        TextMeshProUGUI endBody;
        TextMeshProUGUI endHint;
        Image endPoster;
        Canvas canvasRef;

        public static CutsceneDirector Create()
        {
            var go = new GameObject("~Cutscene");
            var director = go.AddComponent<CutsceneDirector>();
            director.Init();
            Instance = director;
            return director;
        }

        void Init()
        {
            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);

            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 150;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            topImage = CreateBar("TopBar", canvasGo.transform, true);
            bottomImage = CreateBar("BottomBar", canvasGo.transform, false);
            topBar = topImage.rectTransform;
            bottomBar = bottomImage.rectTransform;
            canvasRef = canvas;

            BuildEndCard(canvasGo.transform);
            ApplyBarHeight();
        }

        void BuildEndCard(Transform parent)
        {
            var panelGo = new GameObject("EndCard", typeof(RectTransform), typeof(Image), typeof(CanvasGroup));
            var panel = panelGo.GetComponent<RectTransform>();
            panel.SetParent(parent, false);
            panel.anchorMin = Vector2.zero;
            panel.anchorMax = Vector2.one;
            panel.offsetMin = Vector2.zero;
            panel.offsetMax = Vector2.zero;

            var back = panelGo.GetComponent<Image>();
            back.color = new Color(0.03f, 0.035f, 0.045f, 0.94f);
            back.raycastTarget = false;

            endCard = panelGo.GetComponent<CanvasGroup>();
            endCard.alpha = 0f;
            endCard.blocksRaycasts = false;

            CreateEndText(panelGo.transform, "Title", 64f, new Color(0.93f, 0.88f, 0.78f),
                new Vector2(0f, 170f), new Vector2(1500f, 100f), L.T("end.title"));
            CreateEndText(panelGo.transform, "Body", 28f, new Color(0.82f, 0.78f, 0.72f),
                new Vector2(0f, 10f), new Vector2(1200f, 220f), L.T("end.body"));
            CreateEndText(panelGo.transform, "Hint", 22f, new Color(1f, 0.89f, 0.69f),
                new Vector2(0f, -170f), new Vector2(900f, 60f), L.T("end.any_key"));

            // Постер «Кукольная мастерская» — крючок Акта II на второй странице.
            var posterGo = new GameObject("Poster", typeof(RectTransform), typeof(Image));
            posterGo.transform.SetParent(panelGo.transform, false);
            var posterRt = posterGo.GetComponent<RectTransform>();
            posterRt.anchorMin = new Vector2(0.5f, 0.5f);
            posterRt.anchorMax = new Vector2(0.5f, 0.5f);
            posterRt.pivot = new Vector2(0.5f, 0.5f);
            posterRt.sizeDelta = new Vector2(330f, 440f);
            posterRt.anchoredPosition = new Vector2(0f, 200f);
            endPoster = posterGo.GetComponent<Image>();
            endPoster.sprite = Art.Get("posters/workshop", P.Center);
            endPoster.color = endPoster.sprite == Art.Missing ? Color.clear : Color.white;
            endPoster.raycastTarget = false;

            endTitle = panelGo.transform.Find("Title").GetComponent<TextMeshProUGUI>();
            endBody = panelGo.transform.Find("Body").GetComponent<TextMeshProUGUI>();
            endHint = panelGo.transform.Find("Hint").GetComponent<TextMeshProUGUI>();

            panelGo.SetActive(false);
        }

        void CreateEndText(Transform parent, string name, float size, Color color, Vector2 position,
            Vector2 sizeDelta, string text)
        {
            TextMeshProUGUI label = CreateEndLabel(parent, name, size, color, position, sizeDelta);
            label.text = text;
        }

        TextMeshProUGUI CreateEndLabel(Transform parent, string name, float size, Color color, Vector2 position,
            Vector2 sizeDelta)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position;
            rt.sizeDelta = sizeDelta;

            var label = go.AddComponent<TextMeshProUGUI>();
            label.fontSize = size;
            label.color = color;
            label.alignment = TextAlignmentOptions.Center;
            label.raycastTarget = false;
            try
            {
                label.font = TMP_Settings.defaultFontAsset;
            }
            catch (Exception)
            {
                // Шрифт по умолчанию TMP — если настроек нет, компонент возьмёт свой.
            }

            return label;
        }

        /// <summary>Карточка финала акта: ждёт нажатия любой клавиши, затем гаснет.</summary>
        public IEnumerator PlayEndCard()
        {
            if (endCard == null)
            {
                yield break;
            }

            SetHudVisible(false);

            endCard.gameObject.SetActive(true);
            endTitle.text = L.T("end.title");
            endBody.text = L.T("end.body");
            endHint.text = L.T("end.any_key");
            if (endPoster != null)
            {
                endPoster.color = Color.clear;
            }

            float t = 0f;
            while (t < 0.45f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = Mathf.Clamp01(t / 0.45f);
                yield return null;
            }

            yield return WaitEndKey(3.0f);

            // Вторая страница: крючок Акта II, постер мастерской и статистика забега.
            endTitle.text = L.T("outro.act2.title");
            int secrets = (GameSession.Box13Found ? 1 : 0) + (GameSession.OperaSecretFound ? 1 : 0)
                          + (GameSession.CircusSecretFound ? 1 : 0);
            string stats = string.Format(L.T("outro.stats"), GameSession.Souls, GameSession.Deaths, secrets);
            var lines = new System.Text.StringBuilder();
            lines.Append(L.T("outro.act2.body")).Append("\n\n").Append(stats);
            if (GameSession.OperaSecretFound)
            {
                lines.Append('\n').Append(L.T("end.line_secret_opera"));
            }

            if (GameSession.CircusSecretFound)
            {
                lines.Append('\n').Append(L.T("end.line_secret_circus"));
            }

            if (GameSession.ShadowDefeated)
            {
                lines.Append('\n').Append(L.T("end.line_shadow"));
            }

            if (GameSession.PuppeteerRevealed)
            {
                lines.Append('\n').Append(L.T("end.line_reveal"));
            }

            endBody.text = lines.ToString();
            endHint.text = L.T("end.any_key");
            if (endPoster != null)
            {
                endPoster.color = endPoster.sprite == Art.Missing ? Color.clear : Color.white;
            }

            yield return WaitEndKey(3.0f);

            t = 0f;
            while (t < 0.3f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = 1f - Mathf.Clamp01(t / 0.3f);
                yield return null;
            }

            endCard.gameObject.SetActive(false);
            SetHudVisible(true);
        }

        /// <summary>Скрыть HUD на время финальных карточек (иначе сердца/босс-бар видны поверх).</summary>
        void SetHudVisible(bool visible)
        {
            if (Game.Ctx != null && Game.Ctx.Hud != null)
            {
                Game.Ctx.Hud.gameObject.SetActive(visible);
            }

            // На случай старого/дублированного HUD после переходов между уровнями.
            Hud[] huds = UnityEngine.Object.FindObjectsByType<Hud>(FindObjectsSortMode.None);
            for (int i = 0; i < huds.Length; i++)
            {
                if (huds[i] != null)
                {
                    huds[i].gameObject.SetActive(visible);
                }
            }
        }

        IEnumerator WaitEndKey(float batchTimeout)
        {
            float t = 0f;
            while (!GameInput.AnyKey)
            {
                if (Application.isBatchMode)
                {
                    t += Time.unscaledDeltaTime;
                    if (t > batchTimeout)
                    {
                        break;
                    }
                }

                yield return null;
            }
        }

        /// <summary>Финал Акта II: «Занавес», строки мастерской, титры демо и тизер Акта III.</summary>
        public IEnumerator PlayAct2EndCard()
        {
            if (endCard == null)
            {
                yield break;
            }

            SetHudVisible(false);

            endCard.gameObject.SetActive(true);
            endTitle.text = L.T("end2.title");
            var body = new System.Text.StringBuilder();
            body.Append(L.T("end2.body")).Append("\n\n");
            body.Append(L.T("credits.title")).Append('\n');
            body.Append(L.T("credits.line1")).Append('\n');
            body.Append(L.T("credits.line2")).Append('\n');
            body.Append(L.T("credits.line3")).Append('\n');
            body.Append(L.T("credits.line4")).Append('\n');
            body.Append(L.T("credits.line5"));
            endBody.text = body.ToString();
            endHint.text = L.T("outro.act2.hint");
            if (endPoster != null)
            {
                endPoster.color = endPoster.sprite == Art.Missing ? Color.clear : Color.white;
            }

            GameAudio.PlayTheme("theme_act2_finale", 2.5f);

            float t = 0f;
            while (t < 0.45f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = Mathf.Clamp01(t / 0.45f);
                yield return null;
            }

            yield return WaitEndKey(4.0f);

            endTitle.text = L.T("outro.act3.teaser");
            endBody.text = "";
            endHint.text = L.T("end.any_key");
            yield return WaitEndKey(4.0f);

            t = 0f;
            while (t < 0.35f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = 1f - Mathf.Clamp01(t / 0.35f);
                yield return null;
            }

            endCard.gameObject.SetActive(false);
            SetHudVisible(true);
        }

        /// <summary>
        /// Финал игры: 3 карточки (финал → эпилог → титры). Обычная и истинная концовки
        /// отличаются второй карточкой; титры и возврат в демо-цикл — общие.
        /// Вызывается из GameBootstrap после победы над boss.director.
        /// </summary>
        public IEnumerator PlayFinale(bool trueEnding)
        {
            if (endCard == null)
            {
                yield break;
            }

            SetHudVisible(false);

            // «Голос из зала»: пустая сцена с рупором — финальный образ.
            if (endPoster != null)
            {
                // На финальной карточке постер не нужен: он перекрывал заголовок и текст.
                endPoster.color = Color.clear;
            }

            GameAudio.PlayTheme("theme_act2_finale", 2.5f);
            GameAudio.DuckMusic(0.35f, 8f, 0.6f);

            // --- Страница 1: финальная карточка и статистика забега ---
            var body = new System.Text.StringBuilder();
            body.Append(L.T("end3.body"));
            body.Append("\n\n");
            body.Append(string.Format(L.T("end3.stats"), GameSession.Souls, GameSession.Deaths,
                GameSession.SecretCount));
            if (GameSession.AllBossesDefeated)
            {
                body.Append('\n').Append(L.T("end3.line_bosses"));
            }

            if (GameSession.ShadowDefeated)
            {
                body.Append('\n').Append(L.T("end3.line_shadow"));
            }

            yield return FinaleCard("end3.title", body.ToString(), 3.4f);

            // --- Страница 2: эпилог (обычный или истинный) ---
            yield return FinaleCard(
                trueEnding ? "end3.true.title" : "end3.epilogue.title",
                L.T(trueEnding ? "end3.true.body" : "end3.epilogue.body"), 4.2f);

            // --- Страница 3: титры ---
            var credits = new System.Text.StringBuilder();
            credits.Append(L.T("credits2.line1")).Append('\n');
            credits.Append(L.T("credits2.line2")).Append('\n');
            credits.Append(L.T("credits2.line3")).Append('\n');
            credits.Append(L.T("credits2.line4")).Append('\n');
            credits.Append(L.T("credits2.line5")).Append('\n');
            credits.Append(L.T("credits2.line6")).Append('\n');
            credits.Append(L.T("credits2.line7"));
            yield return FinaleCard("credits2.title", credits.ToString(), 4.6f);

            endCard.alpha = 0f;
            endCard.gameObject.SetActive(false);
            SetHudVisible(true);
            if (endPoster != null)
            {
                // Возвращаем крючок Акта II для следующего прохода демо-цикла.
                endPoster.sprite = Art.Get("posters/workshop", P.Center);
                endPoster.color = endPoster.sprite == Art.Missing ? Color.clear : Color.white;
            }

            if (GameAudio.I != null)
            {
                GameAudio.DuckMusic(1f, 0f, 1f);
            }
        }

        /// <summary>Одна карточка финала: плавный вход, ожидание клавиши, плавный выход.</summary>
        IEnumerator FinaleCard(string titleKey, string body, float batchSeconds)
        {
            endCard.gameObject.SetActive(true);
            endTitle.text = L.T(titleKey);
            endBody.text = body;
            endHint.text = L.T("end.any_key");
            if (endPoster != null)
            {
                // Финальные карточки — текстовые: постер остаётся скрытым (см. PlayFinale).
                endPoster.color = Color.clear;
            }

            float t = 0f;
            while (t < 0.4f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = Mathf.Clamp01(t / 0.4f);
                yield return null;
            }

            endCard.alpha = 1f;
            yield return WaitEndKey(batchSeconds);

            t = 0f;
            while (t < 0.28f)
            {
                t += Time.unscaledDeltaTime;
                endCard.alpha = 1f - Mathf.Clamp01(t / 0.28f);
                yield return null;
            }

            endCard.alpha = 0f;
        }

        Image CreateBar(string name, Transform parent, bool top)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            var rt = go.GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            rt.anchorMin = new Vector2(0f, top ? 1f : 0f);
            rt.anchorMax = new Vector2(1f, top ? 1f : 0f);
            rt.pivot = new Vector2(0.5f, top ? 1f : 0f);
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(0f, 0f);

            var image = go.GetComponent<Image>();
            image.color = Color.black;
            image.raycastTarget = false;
            return image;
        }

        void Update()
        {
            barValue = Mathf.MoveTowards(barValue, barTarget, Time.unscaledDeltaTime * 260f);
            ApplyBarHeight();
        }

        void ApplyBarHeight()
        {
            if (topBar != null)
            {
                topBar.sizeDelta = new Vector2(0f, barValue);
            }

            if (bottomBar != null)
            {
                bottomBar.sizeDelta = new Vector2(0f, barValue);
            }

            float alpha = Mathf.Clamp01(barValue / BarHeight);
            if (topImage != null)
            {
                topImage.color = new Color(0f, 0f, 0f, alpha);
            }

            if (bottomImage != null)
            {
                bottomImage.color = new Color(0f, 0f, 0f, alpha);
            }
        }

        /// <summary>Ключ реплики кат-сцены для конкретного босса (у каждого своя раскадровка).</summary>
        static string BossKey(BossPuppet boss, string part)
        {
            string id = "usher";
            if (boss != null && boss.BossId == "boss.richter")
            {
                id = "richter";
            }
            else if (boss != null && boss.BossId == "boss.bonnie")
            {
                id = "bonnie";
            }
            else if (boss != null && boss.BossId == "boss.shadow")
            {
                id = "shadow";
            }
            else if (boss != null && boss.BossId == "boss.puppeteer")
            {
                id = "puppeteer";
            }
            else if (boss != null && boss.BossId == "boss.black")
            {
                id = "black";
            }
            else if (boss != null && boss.BossId == "boss.director")
            {
                id = "director";
            }

            return "cutscene." + id + "." + part;
        }

        public void PlayBossIntro(BossPuppet boss, Action onDone)
        {
            if (playing || boss == null)
            {
                if (onDone != null)
                {
                    onDone();
                }

                return;
            }

            StartCoroutine(BossIntroRoutine(boss, onDone));
        }

        IEnumerator BossIntroRoutine(BossPuppet boss, Action onDone)
        {
            playing = true;
            barTarget = BarHeight;

            // Кадр 0: голос зала / реплика босса до фокуса на герое.
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(boss, "stage"), 2.0f);
            }

            yield return new WaitForSecondsRealtime(1.2f);

            // Кадр 1: герой крупным планом.
            if (Game.Camera != null && Game.Player != null)
            {
                Game.Camera.FocusOn(Game.Player.transform, 6.0f);
            }

            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(boss, "player"), 2.2f);
            }

            yield return new WaitForSecondsRealtime(1.5f);

            // Кадр 2: босс, титул и первая реплика.
            if (Game.Camera != null && boss != null)
            {
                Game.Camera.FocusOn(boss.transform, 5.0f);
            }

            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(boss, "line1"), 2.6f);
                Game.Hud.ShowBossBar(boss != null ? boss.NameKey : "boss.usher");
                Game.Hud.ShowTitle(boss != null ? boss.NameKey : "boss.usher");
            }

            yield return new WaitForSecondsRealtime(2.2f);

            // Кадр 3: ответ босса.
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(boss, "line2"), 2.2f);
            }

            yield return new WaitForSecondsRealtime(1.6f);

            // Кадр 4: возвращаем обзор и начинаем бой.
            if (Game.Camera != null)
            {
                Game.Camera.EndFocus();
            }

            if (Game.Hud != null)
            {
                Game.Hud.HideSubtitle();
            }

            barTarget = 0f;
            yield return new WaitForSecondsRealtime(0.4f);

            playing = false;
            if (onDone != null)
            {
                onDone();
            }
        }

        public void PlayVictory(BossPuppet boss)
        {
            if (playing)
            {
                return;
            }

            // Снимок id до того, как Die() начнёт разрушать объект босса: иначе Unity-ссылка
            // станет null и победа уйдёт в ветку Администратора (баг с финалом Акта II).
            string bossId = boss != null ? boss.BossId : "";
            StartCoroutine(VictoryRoutine(boss, bossId));
        }

        IEnumerator VictoryRoutine(BossPuppet boss, string bossId)
        {
            playing = true;
            barTarget = BarHeight;

            if (Game.Camera != null && boss != null)
            {
                Game.Camera.FocusOn(boss.transform, 6.4f);
            }

            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(bossId, "victory1"), 2.6f);
            }

            GameAudio.PlayStinger("stinger_victory", 0.8f);
            GameAudio.DuckMusic(0.45f, 2.4f, 0.2f);

            yield return new WaitForSecondsRealtime(1.2f);

            if (Game.Hud != null)
            {
                Game.Hud.HideBossBar();
                Game.Hud.Popup("popup.boss_defeated");
            }

            yield return new WaitForSecondsRealtime(1.4f);

            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle(BossKey(bossId, "victory2"), 2.4f);
            }

            yield return new WaitForSecondsRealtime(1.6f);

            if (Game.Camera != null)
            {
                Game.Camera.EndFocus();
            }

            if (Game.Hud != null)
            {
                Game.Hud.HideSubtitle();
            }

            barTarget = 0f;
            yield return new WaitForSecondsRealtime(0.5f);

            playing = false;
            if (bossId == "boss.richter")
            {
                GameBootstrap.OnRichterDefeated();
            }
            else if (bossId == "boss.bonnie")
            {
                GameBootstrap.OnBonnieDefeated();
            }
            else if (bossId == "boss.puppeteer")
            {
                GameBootstrap.OnPuppeteerDefeated();
            }
            else if (bossId == "boss.black")
            {
                GameBootstrap.OnBlackDefeated();
            }
            else if (bossId == "boss.director")
            {
                GameBootstrap.OnDirectorDefeated();
            }
            else
            {
                GameBootstrap.OnBossDefeated();
            }
        }

        /// <summary>Ключ реплики кат-сцены по id босса (безопасно после уничтожения объекта).</summary>
        static string BossKey(string bossId, string part)
        {
            string id = "usher";
            if (bossId == "boss.richter")
            {
                id = "richter";
            }
            else if (bossId == "boss.bonnie")
            {
                id = "bonnie";
            }
            else if (bossId == "boss.shadow")
            {
                id = "shadow";
            }
            else if (bossId == "boss.puppeteer")
            {
                id = "puppeteer";
            }
            else if (bossId == "boss.black")
            {
                id = "black";
            }
            else if (bossId == "boss.director")
            {
                id = "director";
            }

            return "cutscene." + id + "." + part;
        }

        /// <summary>Мини-сцена твиста о Кукловоде в хабе: нить, свет, три реплики Кристиана.</summary>
        public bool PlayReveal(System.Action onDone = null)
        {
            if (playing)
            {
                if (onDone != null)
                {
                    onDone();
                }

                return false;
            }

            StartCoroutine(RevealRoutine(onDone));
            return true;
        }

        IEnumerator RevealRoutine(System.Action onDone)
        {
            playing = true;
            Transform kris = TraderKris.Current != null ? TraderKris.Current.transform : null;
            if (Game.Camera != null && kris != null)
            {
                Game.Camera.FocusOn(kris, 5.2f);
            }

            Vector2 point = kris != null ? (Vector2)kris.position + new Vector2(0f, 1.4f) : Vector2.zero;
            GameObject thread = new GameObject("RevealThread");
            thread.transform.SetParent(transform, false);
            thread.transform.position = point + new Vector2(0f, 1.2f);
            var sr = thread.AddComponent<SpriteRenderer>();
            sr.sprite = Art.Solid;
            sr.color = new Color(1f, 0.86f, 0.55f, 0.7f);
            sr.sortingOrder = Sorting.Lighting;
            sr.transform.localScale = new Vector3(0.018f, 3.4f, 1f);
            Vfx.Glow(point + new Vector2(0f, 2.2f), 2.8f, new Color(1f, 0.85f, 0.5f), 5f);
            GameAudio.DuckMusic(0.4f, 5.5f, 0.35f);

            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("cutscene.kris.reveal1", 2.8f);
            }

            yield return new WaitForSecondsRealtime(3.0f);
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("cutscene.kris.reveal2", 3.2f);
            }

            yield return new WaitForSecondsRealtime(3.4f);
            if (Game.Hud != null)
            {
                Game.Hud.ShowSubtitle("cutscene.kris.reveal3", 3.4f);
            }

            yield return new WaitForSecondsRealtime(3.6f);
            if (Game.Hud != null)
            {
                Game.Hud.Popup("voice.reveal");
                Game.Hud.HideSubtitle();
            }

            if (thread != null)
            {
                Destroy(thread, 0.2f);
            }

            if (Game.Camera != null)
            {
                Game.Camera.EndFocus();
            }

            GameSession.PuppeteerRevealed = true;
            SaveManager.Save();
            if (GameAudio.I != null)
            {
                GameAudio.DuckMusic(1f, 0f, 0.8f);
            }

            yield return new WaitForSecondsRealtime(0.4f);
            playing = false;
            if (onDone != null)
            {
                onDone();
            }
        }
    }
}
