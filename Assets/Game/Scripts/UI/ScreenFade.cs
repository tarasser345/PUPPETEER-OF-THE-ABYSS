using System.Collections;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>Затемнение экрана. Живёт на отдельном объекте и переживает пересборку уровня.</summary>
    public class ScreenFade : MonoBehaviour
    {
        public static ScreenFade I { get; private set; }

        float alpha;
        Texture2D black;

        void Awake()
        {
            I = this;
            black = new Texture2D(1, 1, TextureFormat.RGBA32, false);
            black.SetPixel(0, 0, Color.black);
            black.Apply();
            alpha = 1f;
        }

        void OnDestroy()
        {
            if (I == this)
            {
                I = null;
            }

            if (black != null)
            {
                Destroy(black);
            }
        }

        public void SetAlpha(float a)
        {
            alpha = Mathf.Clamp01(a);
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
                yield break;
            }

            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                alpha = Mathf.Lerp(start, target, Mathf.Clamp01(t / duration));
                yield return null;
            }

            alpha = target;
        }

        void OnGUI()
        {
            if (alpha <= 0.001f)
            {
                return;
            }

            GUI.depth = 100;
            Color prev = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, alpha);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), black);
            GUI.color = prev;
        }
    }
}
