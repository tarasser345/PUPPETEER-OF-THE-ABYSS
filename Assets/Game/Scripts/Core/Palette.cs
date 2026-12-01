using UnityEngine;

namespace Puppeteers
{
    /// <summary>Палитра проекта. Все цвета — из единого «чернильного» набора.</summary>
    public static class Palette
    {
        public static readonly Color Ink = Hex("0A0C10");
        public static readonly Color Deep = Hex("12161F");
        public static readonly Color Slate = Hex("1C2431");
        public static readonly Color Teal = Hex("2C4A52");
        public static readonly Color Moss = Hex("3F5B4E");
        public static readonly Color Wine = Hex("6E2430");
        public static readonly Color Ember = Hex("C4552E");
        public static readonly Color Amber = Hex("E0A45C");
        public static readonly Color Candle = Hex("FFE3B0");
        public static readonly Color Bone = Hex("D9CDB8");
        public static readonly Color Porcelain = Hex("EFE6D6");
        public static readonly Color Gold = Hex("B08A3E");

        public static Color Hex(string hex)
        {
            Color c;
            if (ColorUtility.TryParseHtmlString("#" + hex, out c))
            {
                return c;
            }

            return Color.magenta;
        }

        public static Color WithAlpha(this Color c, float a)
        {
            c.a = a;
            return c;
        }

        public static Color Mul(this Color c, float k)
        {
            return new Color(c.r * k, c.g * k, c.b * k, c.a);
        }

        /// <summary>Плавно пульсирующий янтарный свет — используется в подсветке и софитах.</summary>
        public static Color Flicker(Color baseColor, float t, float amount = 0.08f, float speed = 3.1f)
        {
            float k = 1f + Mathf.Sin(t * speed) * amount + Mathf.Sin(t * speed * 2.7f + 1.3f) * amount * 0.4f;
            return baseColor.Mul(k);
        }
    }
}
