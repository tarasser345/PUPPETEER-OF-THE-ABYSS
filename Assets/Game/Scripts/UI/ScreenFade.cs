using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace Puppeteers
{
    /// <summary>
    /// Затемнение экрана на uGUI (без IMGUI): живёт на отдельном объекте, переживает пересборку уровня.
    /// Canvas Overlay с чёрным Image, альфа управляется корутинами фейдов.
    /// </summary>
    public class ScreenFade : MonoBehaviour
    {
        public static ScreenFade I { get; private set; }

        float alpha;
        Image image;

        void Awake()
        {
            I = this;
            Build();
            alpha = 1f;
            Apply();
        }

        void Build()
        {
            var canvasGo = new GameObject("FadeCanvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 400;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            var imageGo = new GameObject("Fade", typeof(RectTransform), typeof(Image));
            imageGo.transform.SetParent(canvasGo.transform, false);
            image = imageGo.GetComponent<Image>();
            image.color = Color.black;
            image.raycastTarget = false;
            var rt = image.rectTransform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        void OnDestroy()
        {
            if (I == this)
            {
                I = null;
            }
        }

        void Update()
        {
            Apply();
        }

        void Apply()
        {
            if (image == null)
            {
                return;
            }

            Color c = image.color;
            c.a = Mathf.Clamp01(alpha);
            image.color = c;
            bool visible = alpha > 0.001f;
            if (image.gameObject.activeSelf != visible)
            {
                image.gameObject.SetActive(visible);
            }
        }

        public void SetAlpha(float a)
        {
            alpha = Mathf.Clamp01(a);
            Apply();
        }

        public IEnumerator FadeIn(float duration)
        {
            yield return FadeTo(0f, duration);
        }

        public IEnumerator FadeOut(float duration)
        {
            yield return FadeTo(1f, duration);
        }

        IEnumerator FadeTo(float target, float duration)
        {
            float start = alpha;
            float t = 0f;
            if (duration <= 0f)
            {
                alpha = target;
                Apply();
                yield break;
            }

            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                alpha = Mathf.Lerp(start, target, Mathf.Clamp01(t / duration));
                Apply();
                yield return null;
            }

            alpha = target;
            Apply();
        }
    }
}
