// LDtk 1.5.3 project model + parsing (dependency-free, Unity-compatible C#).
using System;
using System.Collections.Generic;
using System.Globalization;

namespace Puppeteers.LDtk
{
    public sealed class LdtkFieldValue
    {
        public string Identifier;
        public string Type;
        public LdtkJson Value;

        public string AsString(string fallback = "")
        {
            return Value != null ? Value.AsString(fallback) : fallback;
        }

        public int AsInt(int fallback = 0)
        {
            return Value != null ? Value.AsInt(fallback) : fallback;
        }

        public float AsFloat(float fallback = 0f)
        {
            return Value != null ? Value.AsFloat(fallback) : fallback;
        }

        public bool AsBool(bool fallback = false)
        {
            return Value != null ? Value.AsBool(fallback) : fallback;
        }
    }

    public sealed class LdtkEntity
    {
        public string Identifier;
        public int DefUid;
        public int GridX;
        public int GridY;
        public int PxX;
        public int PxY;
        public int Width;
        public int Height;
        public float PivotX;
        public float PivotY;
        public string Iid;
        public readonly Dictionary<string, LdtkFieldValue> Fields = new Dictionary<string, LdtkFieldValue>();

        public string FieldString(string field, string fallback = "")
        {
            LdtkFieldValue value;
            return Fields.TryGetValue(field, out value) ? value.AsString(fallback) : fallback;
        }

        public int FieldInt(string field, int fallback = 0)
        {
            LdtkFieldValue value;
            return Fields.TryGetValue(field, out value) ? value.AsInt(fallback) : fallback;
        }

        public bool FieldBool(string field, bool fallback = false)
        {
            LdtkFieldValue value;
            return Fields.TryGetValue(field, out value) ? value.AsBool(fallback) : fallback;
        }

        public override string ToString()
        {
            return Identifier + "@" + GridX + "," + GridY;
        }
    }

    public sealed class LdtkLayer
    {
        public string Identifier;
        public string Type;             // IntGrid, Tiles, AutoLayer, Entities
        public int CellWidth;
        public int CellHeight;
        public int GridSize;
        public int LayerDefUid;
        public readonly List<LdtkEntity> Entities = new List<LdtkEntity>();
        public readonly List<LdtkFieldValue> Fields = new List<LdtkFieldValue>();
        public int[] IntGridCsv = new int[0];

        public int CellValue(int col, int row)
        {
            if (col < 0 || col >= CellWidth || row < 0 || row >= CellHeight)
            {
                return 0;
            }

            int index = row * CellWidth + col;
            return index < IntGridCsv.Length ? IntGridCsv[index] : 0;
        }
    }

    public sealed class LdtkLevel
    {
        public string Identifier;
        public string Iid;
        public int Uid;
        public int PxWid;
        public int PxHei;
        public int WorldX;
        public int WorldY;
        public readonly List<LdtkFieldValue> Fields = new List<LdtkFieldValue>();
        public readonly Dictionary<string, LdtkLayer> Layers = new Dictionary<string, LdtkLayer>();

        public LdtkFieldValue Field(string identifier)
        {
            for (int i = 0; i < Fields.Count; i++)
            {
                if (Fields[i].Identifier == identifier)
                {
                    return Fields[i];
                }
            }

            return null;
        }

        public string FieldString(string identifier, string fallback = "")
        {
            LdtkFieldValue value = Field(identifier);
            return value != null ? value.AsString(fallback) : fallback;
        }

        public float FieldFloat(string identifier, float fallback = 0f)
        {
            LdtkFieldValue value = Field(identifier);
            return value != null ? value.AsFloat(fallback) : fallback;
        }

        public bool FieldBool(string identifier, bool fallback = false)
        {
            LdtkFieldValue value = Field(identifier);
            return value != null ? value.AsBool(fallback) : fallback;
        }

        public LdtkLayer Layer(string identifier)
        {
            LdtkLayer layer;
            return Layers.TryGetValue(identifier, out layer) ? layer : null;
        }

        public LdtkLayer Collisions
        {
            get { return Layer("Collisions"); }
        }

        public LdtkLayer EntitiesLayer
        {
            get { return Layer("Entities"); }
        }

        public int CellWidth
        {
            get
            {
                LdtkLayer layer = Collisions;
                return layer != null ? layer.CellWidth : PxWid / 16;
            }
        }

        public int CellHeight
        {
            get
            {
                LdtkLayer layer = Collisions;
                return layer != null ? layer.CellHeight : PxHei / 16;
            }
        }

        public int CellValue(int col, int row)
        {
            LdtkLayer layer = Collisions;
            return layer != null ? layer.CellValue(col, row) : 0;
        }

        /// <summary>World-space feet position of a cell (matches LevelRuntime.CellFloor).</summary>
        public void CellFloor(int col, int row, out float x, out float y)
        {
            x = col + 0.5f;
            y = CellHeight - 1 - row;
        }
    }

    public sealed class LdtkProject
    {
        public string JsonVersion;
        public string Iid;
        public string WorldLayout;
        public readonly List<LdtkLevel> Levels = new List<LdtkLevel>();

        public LdtkLevel FindLevel(string identifier)
        {
            for (int i = 0; i < Levels.Count; i++)
            {
                if (Levels[i].Identifier == identifier)
                {
                    return Levels[i];
                }
            }

            return null;
        }

        public static LdtkProject LoadFromJson(string json)
        {
            LdtkJson root = LdtkJsonParser.Parse(json);
            var project = new LdtkProject
            {
                JsonVersion = root["jsonVersion"].AsString(),
                Iid = root["iid"].AsString(),
                WorldLayout = root["worldLayout"].AsString()
            };

            foreach (LdtkJson levelJson in root["levels"].AsArray())
            {
                project.Levels.Add(ParseLevel(levelJson));
            }

            return project;
        }

        static LdtkLevel ParseLevel(LdtkJson json)
        {
            var level = new LdtkLevel
            {
                Identifier = json["identifier"].AsString(),
                Iid = json["iid"].AsString(),
                Uid = json["uid"].AsInt(),
                PxWid = json["pxWid"].AsInt(),
                PxHei = json["pxHei"].AsInt(),
                WorldX = json["worldX"].AsInt(),
                WorldY = json["worldY"].AsInt()
            };

            foreach (LdtkJson field in json["fieldInstances"].AsArray())
            {
                level.Fields.Add(ParseField(field));
            }

            foreach (LdtkJson layerJson in json["layerInstances"].AsArray())
            {
                string identifier = layerJson["__identifier"].AsString();
                if (string.IsNullOrEmpty(identifier))
                {
                    continue;
                }

                var layer = new LdtkLayer
                {
                    Identifier = identifier,
                    Type = layerJson["__type"].AsString(),
                    CellWidth = layerJson["__cWid"].AsInt(),
                    CellHeight = layerJson["__cHei"].AsInt(),
                    GridSize = layerJson["__gridSize"].AsInt(16),
                    LayerDefUid = layerJson["layerDefUid"].AsInt()
                };

                if (layer.Type == "IntGrid" || layer.Type == "AutoLayer")
                {
                    List<LdtkJson> csv = layerJson["intGridCsv"].AsArray();
                    layer.IntGridCsv = new int[csv.Count];
                    for (int i = 0; i < csv.Count; i++)
                    {
                        layer.IntGridCsv[i] = csv[i].AsInt();
                    }
                }

                foreach (LdtkJson entityJson in layerJson["entityInstances"].AsArray())
                {
                    layer.Entities.Add(ParseEntity(entityJson));
                }

                level.Layers[identifier] = layer;
            }

            return level;
        }

        static LdtkEntity ParseEntity(LdtkJson json)
        {
            List<LdtkJson> grid = json["__grid"].AsArray();
            List<LdtkJson> px = json["px"].AsArray();
            List<LdtkJson> pivot = json["__pivot"].AsArray();
            var entity = new LdtkEntity
            {
                Identifier = json["__identifier"].AsString(),
                DefUid = json["defUid"].AsInt(),
                Iid = json["iid"].AsString(),
                Width = json["width"].AsInt(),
                Height = json["height"].AsInt(),
                GridX = grid.Count > 0 ? grid[0].AsInt() : 0,
                GridY = grid.Count > 1 ? grid[1].AsInt() : 0,
                PxX = px.Count > 0 ? px[0].AsInt() : 0,
                PxY = px.Count > 1 ? px[1].AsInt() : 0,
                PivotX = pivot.Count > 0 ? pivot[0].AsFloat() : 0.5f,
                PivotY = pivot.Count > 1 ? pivot[1].AsFloat() : 1f
            };

            foreach (LdtkJson field in json["fieldInstances"].AsArray())
            {
                LdtkFieldValue value = ParseField(field);
                entity.Fields[value.Identifier] = value;
            }

            return entity;
        }

        static LdtkFieldValue ParseField(LdtkJson json)
        {
            return new LdtkFieldValue
            {
                Identifier = json["__identifier"].AsString(),
                Type = json["__type"].AsString(),
                Value = json["__value"]
            };
        }
    }
}
