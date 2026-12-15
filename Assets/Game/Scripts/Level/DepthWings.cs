using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Phase 4: world-space foreground silhouettes (крылья из fg_<id>), проходящие мимо
    /// героя. Это те же колонны/драпировки/балки, что уже обрамляют локацию, но теперь они
    /// стоят в мире на реальном полу и перекрывают персонажа — как передний план в Hollow Knight.
    /// Не коллайдеры: только визуал; слой ниже HUD и выше игровых слоёв/света.
    /// </summary>
    [DefaultExecutionOrder(11050)]
    public class DepthWings : MonoBehaviour
    {
        public static DepthWings Active { get; private set; }

        const float WingHeightMul = 1.22f;   // чуть выше кадра: верх уходит за край, низ стоит на полу
        const float Step = 27f;             // шаг между силуэтами по X (юниты мира)
        const float First = 18f;            // не перекрываем точку старта героя
        const float ShiftFactor = 0.16f;    // лёгкий параллакс: ближний план движется быстрее мира
        const int Order = Sorting.Hud - 12; // 88: выше Player/Vfx/Lighting, ниже полного fg (90) и HUD

        Camera cam;
        Vector2 anchor;
        Transform[] wings;
        Vector3[] bases;

        public int Count { get { return wings != null ? wings.Length : 0; } }

        public static DepthWings Create(LevelRuntime rt)
        {
            if (rt == null || rt.Def == null)
            {
                return null;
            }

            string id = rt.Def.Id;
            if (id == "arena")
            {
                // Чистая арена без обзорных кулис: там важна максимальная читаемость боя.
                return null;
            }

            var go = new GameObject("DepthWings");
            go.transform.SetParent(rt.Root, false);
            var dw = go.AddComponent<DepthWings>();
            if (!dw.Build(rt, id))
            {
                Destroy(go);
                return null;
            }

            Active = dw;
            return dw;
        }

        bool Build(LevelRuntime rt, string id)
        {
            float viewH = Mathf.Max(3f, rt.Def.CameraSize) * 2f;
            float targetH = viewH * WingHeightMul;

            var placed = new System.Collections.Generic.List<Transform>();
            var placedBase = new System.Collections.Generic.List<Vector3>();
            int idx = 0;
            for (float x = First; x < rt.Width - 6f; x += Step, idx++)
            {
                string side = (idx % 2 == 0) ? "l" : "r";
                Sprite sprite = Art.Get("env/parts_soft/" + id + "_wing_" + side, P.Center);
                if (sprite == Art.Missing)
                {
                    continue;
                }

                float floorY;
                if (!FindFloorY(rt, Mathf.RoundToInt(x), out floorY))
                {
                    continue;
                }

                float scale = targetH / Mathf.Max(0.01f, sprite.bounds.size.y);
                var sr = Util.NewRenderer("DepthWing_" + idx + "_" + side, transform, Order);
                sr.sprite = sprite;
                sr.transform.localScale = new Vector3(scale, scale, 1f);
                // Чуть приглушаем: силуэт на переднем плане не должен спорить с героем/врагами.
                sr.color = new Color(0.84f, 0.85f, 0.88f, 0.93f);
                // Низ колонны уходит на 0.45 юнита ниже пола, чтобы не было щели на стыке.
                Vector3 pos = new Vector3(x, floorY - 0.45f + targetH * 0.5f, 0f);
                sr.transform.localPosition = pos;
                placed.Add(sr.transform);
                placedBase.Add(pos);
            }

            if (placed.Count == 0)
            {
                return false;
            }

            wings = placed.ToArray();
            bases = placedBase.ToArray();
            anchor = rt.Bounds.center;
            cam = Camera.main;
            return true;
        }

        static bool FindFloorY(LevelRuntime rt, int column, out float floorY)
        {
            floorY = 0f;
            int c0 = Mathf.Clamp(column, 0, rt.Width - 1);
            for (int off = 0; off < 7; off++)
            {
                int c = Mathf.Clamp(c0 + ((off % 2 == 0) ? (off / 2) : -(off / 2 + 1)), 0, rt.Width - 1);
                for (int row = 1; row < rt.Height; row++)
                {
                    char cell = rt.Cell(c, row);
                    char below = rt.Cell(c, row + 1);
                    if (cell != '#' && cell != '^' && (below == '#' || below == '='))
                    {
                        floorY = rt.CellFloor(c, row).y;
                        return true;
                    }
                }
            }

            return false;
        }

        void LateUpdate()
        {
            if (wings == null || wings.Length == 0)
            {
                return;
            }

            if (cam == null)
            {
                cam = Camera.main;
            }

            float ox = cam != null ? (cam.transform.position.x - anchor.x) * ShiftFactor : 0f;
            for (int i = 0; i < wings.Length; i++)
            {
                if (wings[i] == null)
                {
                    continue;
                }

                Vector3 p = bases[i];
                p.x += ox;
                wings[i].localPosition = p;
            }
        }

        void OnDestroy()
        {
            if (Active == this)
            {
                Active = null;
            }
        }
    }
}