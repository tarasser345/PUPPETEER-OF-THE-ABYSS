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
        SpriteRenderer fold;
        Color baseTint = new Color(0.62f, 0.52f, 0.44f, 0.92f);
        float sway;
        const float FoldAlpha = 0.48f;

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
            baseTint = TintFor(levelId);
            // Фаза 2: живописный занавес, вырезанный из bg_opera (make_curtain_velvet.py),
            // вместо старого плоского красного env/curtain. Fallback — старый спрайт.
            Sprite velvet = Art.Get("env/curtain_velvet", P.Base);
            bool useVelvet = velvet != Art.Missing;
            for (int i = 0; i < halves.Length; i++)
            {
                var sr = Util.NewRenderer("Half" + i, transform, Sorting.Enemy + 1);
                sr.sprite = useVelvet ? velvet : Art.Get("env/curtain", P.Base);
                if (useVelvet)
                {
                    Color vt = Color.Lerp(Color.white, baseTint, 0.32f);
                    vt.a = 0.97f;
                    sr.color = vt;
                    sr.flipX = i == 0;
                }
                else
                {
                    // fallback: старый ярко-красный занавес приглушён под палитру биома
                    sr.color = baseTint;
                }
                sr.transform.localPosition = new Vector3(i == 0 ? -0.5f : 0.5f, 0f, 0f);
                sr.transform.localScale = new Vector3(0.5f, 0.62f, 1f);
                halves[i] = sr;
            }

            // Мягкая тень по центру: добавляет объём плоскому полотну, не меняя силуэт/коллайдер.
            fold = Util.NewRenderer("Fold", transform, Sorting.Enemy + 2);
            fold.sprite = Art.Glow;
            fold.transform.localPosition = new Vector3(0f, 1.28f, 0f);
            fold.transform.localScale = new Vector3(1.5f, 2.5f, 1f);
            fold.color = new Color(0.025f, 0.018f, 0.02f, FoldAlpha);
        }

        /// <summary>
        /// Биомный тинт интерактивного занавеса: вместо ярко-красного (0.92,0.82,0.82) —
        /// приглушённые оттенки палитры локации. Интерактив/коллайдер/лор не меняются.
        /// </summary>
        static Color TintFor(string level)
        {
            switch (level)
            {
                case "circus":
                    return new Color(0.72f, 0.52f, 0.34f, 0.92f);   // охра/умбра шатра
                case "workshop":
                    return new Color(0.64f, 0.54f, 0.40f, 0.92f);   // латунь/сепия мастерской
                case "opera":
                    return new Color(0.70f, 0.44f, 0.44f, 0.94f);   // приглушённое вино
                case "foyer":
                    return new Color(0.60f, 0.54f, 0.44f, 0.92f);   // изумрудно-золотая гостиная
                case "tutorial":
                    return new Color(0.60f, 0.52f, 0.44f, 0.92f);   // закулисье: пыль/сепия
                case "ice":
                    return new Color(0.48f, 0.59f, 0.70f, 0.90f);   // холодный лёд
                case "corridor":
                    return new Color(0.58f, 0.47f, 0.36f, 0.92f);   // umber коридора
                case "cabinet":
                    return new Color(0.60f, 0.44f, 0.38f, 0.92f);   // махагон/золото
                case "trial":
                    return new Color(0.52f, 0.49f, 0.44f, 0.92f);   // камень/кость
                default:
                    return new Color(0.62f, 0.52f, 0.44f, 0.92f);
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
                    c.a = baseTint.a * (1f - k * 0.55f);
                    halves[i].color = c;
                }

                if (fold != null)
                {
                    Color fc = fold.color;
                    fc.a = FoldAlpha * (1f - k);
                    fold.color = fc;
                }

                yield return null;
            }

            if (fold != null)
            {
                fold.gameObject.SetActive(false);
            }
        }
    }
}
