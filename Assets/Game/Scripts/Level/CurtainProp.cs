using System.Collections;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Интерактивный занавес: пока цел — перекрывает проход и подсказывает «срезать».
    /// За занавесом спрятаны секреты, у каждой локации свой: ложа №13 (Фойе),
    /// «Ложа для глухих» (Опера), «Клетка без номера» (Цирк). Флаги и срезы сохраняются.
    /// </summary>
    public class CurtainProp : MonoBehaviour, IInteractable
    {
        public string PromptKey
        {
            get { return "interact.curtain"; }
        }

        public Vector2 Position
        {
            get { return transform.position; }
        }

        public bool IsCut { get; private set; }

        string levelId = "foyer";
        string curtainKey = "foyer:0";
        BoxCollider2D blocker;
        readonly SpriteRenderer[] halves = new SpriteRenderer[2];
        float sway;

        public static CurtainProp Create(Transform parent, Vector2 floor, string levelId, string curtainKey)
        {
            var go = new GameObject("CurtainProp");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(floor.x, floor.y, 0f);
            go.layer = Layers.Interact;

            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(2.1f, 2.7f);
            col.offset = new Vector2(0f, 1.35f);

            var curtain = go.AddComponent<CurtainProp>();
            curtain.blocker = col;
            curtain.levelId = string.IsNullOrEmpty(levelId) ? "foyer" : levelId;
            curtain.curtainKey = string.IsNullOrEmpty(curtainKey) ? curtain.levelId + ":0" : curtainKey;
            curtain.Build();
            return curtain;
        }

        void Build()
        {
            for (int i = 0; i < halves.Length; i++)
            {
                var sr = Util.NewRenderer("Half" + i, transform, Sorting.Enemy + 1);
                sr.sprite = Art.Get("env/curtain", P.Base);
                sr.color = new Color(0.92f, 0.82f, 0.82f);
                sr.transform.localPosition = new Vector3(i == 0 ? -0.5f : 0.5f, 0f, 0f);
                sr.transform.localScale = new Vector3(0.5f, 0.62f, 1f);
                halves[i] = sr;
            }
        }

        void Update()
        {
            if (IsCut)
            {
                return;
            }

            sway += Time.deltaTime;
            float angle = Mathf.Sin(sway * 0.7f) * 0.5f;
            for (int i = 0; i < halves.Length; i++)
            {
                if (halves[i] != null)
                {
                    halves[i].transform.localRotation = Quaternion.Euler(0f, 0f, angle * (i == 0 ? 1f : -1f));
                }
            }
        }

        public bool CanInteract(PlayerController player)
        {
            return !IsCut;
        }

        public void Interact(PlayerController player)
        {
            if (IsCut)
            {
                return;
            }

            IsCut = true;
            GameSession.CutCurtains.Add(curtainKey);
            if (levelId == "foyer")
            {
                GameSession.CurtainCut = true;
            }

            SaveManager.Save();

            if (blocker != null)
            {
                blocker.enabled = false;
            }

            Vector2 point = (Vector2)transform.position + new Vector2(0f, 1.4f);
            Vfx.Slash(point, 75f, 2.2f, Palette.Candle);
            Vfx.Sparks(point, Vector2.right, 18, Palette.Wine);
            GameAudio.Play(Sfx.Riposte, 0.8f);

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.curtain_cut");
                Game.Hud.SetPrompt(null);
            }

            SoulPickup.Spawn((Vector2)transform.position + new Vector2(0f, 0.6f), 12);
            OpenSecret();
            StartCoroutine(CutRoutine());
        }

        /// <summary>Секрет за занавесом: у каждой локации свой лор, флаг и награда.</summary>
        void OpenSecret()
        {
            string titleKey = null;
            string bodyKey = null;
            switch (levelId)
            {
                case "foyer":
                    if (!GameSession.Box13Found)
                    {
                        GameSession.Box13Found = true;
                        GameSession.AddSouls(30);
                        titleKey = "playbill.box13.title";
                        bodyKey = "playbill.box13.body";
                    }

                    break;

                case "opera":
                    if (!GameSession.OperaSecretFound)
                    {
                        GameSession.OperaSecretFound = true;
                        GameSession.MaxHearts++;
                        GameSession.AddSouls(40);
                        GameSession.HealFull();
                        titleKey = "secret.opera.title";
                        bodyKey = "secret.opera.body";
                    }

                    break;

                case "circus":
                    if (!GameSession.CircusSecretFound)
                    {
                        GameSession.CircusSecretFound = true;
                        GameSession.AddSouls(60);
                        GameSession.HealFull();
                        titleKey = "secret.circus.title";
                        bodyKey = "secret.circus.body";
                    }

                    break;
            }

            if (titleKey == null)
            {
                return;
            }

            SaveManager.Save();
            LorePanel panel = LorePanel.Instance != null ? LorePanel.Instance : LorePanel.Create();
            panel.Open(titleKey, bodyKey);

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.secret_room");
            }
        }

        IEnumerator CutRoutine()
        {
            float t = 0f;
            while (t < 0.8f)
            {
                t += Time.deltaTime;
                float k = Mathf.Clamp01(t / 0.8f);
                for (int i = 0; i < halves.Length; i++)
                {
                    if (halves[i] == null)
                    {
                        continue;
                    }

                    float dir = i == 0 ? -1f : 1f;
                    halves[i].transform.localRotation = Quaternion.Euler(0f, 0f, dir * (12f + 40f * k));
                    halves[i].transform.localPosition = new Vector3(
                        (i == 0 ? -0.5f : 0.5f) - dir * 0.15f * k, -0.2f * k, 0f);
                    Color c = halves[i].color;
                    c.a = 1f - k * 0.45f;
                    halves[i].color = c;
                }

                yield return null;
            }
        }
    }
}
