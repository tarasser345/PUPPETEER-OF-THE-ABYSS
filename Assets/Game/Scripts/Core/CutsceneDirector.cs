using System;
using System.Collections;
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

            ApplyBarHeight();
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

            if (Game.Camera != null && boss != null)
            {
                Game.Camera.FocusOn(boss.transform, 5.4f);
            }

            barTarget = BarHeight;
            yield return new WaitForSecondsRealtime(0.45f);

            if (Game.Hud != null)
            {
                Game.Hud.ShowBossBar("boss.usher");
                Game.Hud.ShowTitle("boss.usher");
            }

            yield return new WaitForSecondsRealtime(1.8f);

            if (Game.Camera != null)
            {
                Game.Camera.EndFocus();
            }

            barTarget = 0f;
            yield return new WaitForSecondsRealtime(0.45f);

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

            StartCoroutine(VictoryRoutine(boss));
        }

        IEnumerator VictoryRoutine(BossPuppet boss)
        {
            playing = true;

            if (Game.Camera != null && boss != null)
            {
                Game.Camera.FocusOn(boss.transform, 6.2f);
            }

            barTarget = BarHeight;
            yield return new WaitForSecondsRealtime(1.1f);

            if (Game.Hud != null)
            {
                Game.Hud.HideBossBar();
                Game.Hud.Popup("popup.boss_defeated");
            }

            yield return new WaitForSecondsRealtime(1.8f);

            if (Game.Camera != null)
            {
                Game.Camera.EndFocus();
            }

            barTarget = 0f;
            yield return new WaitForSecondsRealtime(0.5f);

            playing = false;
            GameBootstrap.GoToLevel("end");
        }
    }
}
