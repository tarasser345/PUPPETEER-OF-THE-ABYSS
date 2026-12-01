using System.Collections.Generic;
using UnityEngine;

namespace Puppeteers
{
    /// <summary>РћРїРёСЃР°РЅРёРµ СѓСЂРѕРІРЅСЏ: РјРµС‚Р°РґР°РЅРЅС‹Рµ + ASCII-РєР°СЂС‚Р°.</summary>
    public sealed class LevelDef
    {
        public string Id = "tutorial";
        public string NameKey = "level.tutorial";
        public string NextLevel = "";
        public string Background = "backstage";
        public float CameraSize = 7.4f;
        public string[] Rows = new string[0];
        public int Width;
        public int Height;
        public string SourceName = "";
    }

    /// <summary>РЎРѕР±СЂР°РЅРЅС‹Р№ СѓСЂРѕРІРµРЅСЊ: СЃРµС‚РєР°, РіСЂР°РЅРёС†С‹, Р·Р°СЃРїР°РІРЅРµРЅРЅС‹Рµ РѕР±СЉРµРєС‚С‹.</summary>
    public sealed class LevelRuntime
    {
        public LevelDef Def;
        public Transform Root;
        public int Width;
        public int Height;
        public char[] Cells;
        public Bounds Bounds;
        public Vector2 PlayerSpawn = new Vector2(3f, 4f);

        public readonly List<Collider2D> OneWay = new List<Collider2D>();
        public readonly List<IEnemy> Enemies = new List<IEnemy>();
        public readonly List<Checkpoint> Lanterns = new List<Checkpoint>();
        public readonly List<TutorialZone> Zones = new List<TutorialZone>();
        public Door Door;

        public char Cell(int col, int row)
        {
            if (col < 0 || col >= Width || row < 0 || row >= Height)
            {
                return '#';
            }

            return Cells[row * Width + col];
        }

        public bool IsSolid(int col, int row)
        {
            return Cell(col, row) == '#';
        }

        /// <summary>Р¦РµРЅС‚СЂ РєР»РµС‚РєРё (row СЃС‡РёС‚Р°РµС‚СЃСЏ СЃРІРµСЂС…Сѓ РІРЅРёР·).</summary>
        public Vector2 CellCenter(int col, int row)
        {
            return new Vector2(col + 0.5f, Height - 1 - row + 0.5f);
        }

        /// <summary>РўРѕС‡РєР° В«РїРѕР»Р°В» РєР»РµС‚РєРё вЂ” РїРѕ РЅРµР№ СЃС‚Р°РІРёРј РЅРѕРіРё РїРµСЂСЃРѕРЅР°Р¶РµР№.</summary>
        public Vector2 CellFloor(int col, int row)
        {
            return new Vector2(col + 0.5f, Height - 1 - row);
        }

        public void AddEnemy(IEnemy enemy)
        {
            if (enemy != null)
            {
                Enemies.Add(enemy);
            }
        }
    }
}
