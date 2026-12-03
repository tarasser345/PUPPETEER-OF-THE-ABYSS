using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Старые оборванные афиши на заднем плане заброшенного театра (идея агента).
    /// Картинки генерируются агентом-художником и лежат в Resources/Art/posters.
    /// Пока файла нет — на его месте висит выцветший лист бумаги (fallback).
    /// </summary>
    public class PosterWall : MonoBehaviour
    {
        struct Spot
        {
            public string Id;
            public float X;
            public float Y;
            public float Scale;
            public float Rotation;
        }

        static readonly Spot[] FoyerSpots =
        {
            new Spot { Id = "richter", X = 23f, Y = 9.1f, Scale = 0.6f, Rotation = 1.2f },
            new Spot { Id = "bonnie", X = 33f, Y = 8.4f, Scale = 0.64f, Rotation = -0.8f },
            new Spot { Id = "soulless", X = 43f, Y = 9.2f, Scale = 0.58f, Rotation = 2.2f },
            new Spot { Id = "box13", X = 53f, Y = 8.5f, Scale = 0.6f, Rotation = -2.4f },
            new Spot { Id = "intermission", X = 63f, Y = 9f, Scale = 0.62f, Rotation = 1.7f },
            new Spot { Id = "workshop", X = 73f, Y = 8.3f, Scale = 0.66f, Rotation = -1.1f },
            new Spot { Id = "shadow", X = 83f, Y = 9.3f, Scale = 0.58f, Rotation = 2.6f },
            new Spot { Id = "bow", X = 93f, Y = 8.7f, Scale = 0.6f, Rotation = -2f },
            new Spot { Id = "voice", X = 103f, Y = 9.1f, Scale = 0.58f, Rotation = 1.8f }
        };

        static readonly Spot[] OperaSpots =
        {
            new Spot { Id = "richter", X = 36f, Y = 9.4f, Scale = 0.62f, Rotation = -1.4f },
            new Spot { Id = "box13", X = 72f, Y = 9.1f, Scale = 0.58f, Rotation = 1.9f },
            new Spot { Id = "workshop", X = 108f, Y = 9.3f, Scale = 0.6f, Rotation = -2.1f }
        };

        static readonly Spot[] CircusSpots =
        {
            new Spot { Id = "bonnie", X = 30f, Y = 9.1f, Scale = 0.64f, Rotation = 1.5f },
            new Spot { Id = "shadow", X = 72f, Y = 9.4f, Scale = 0.56f, Rotation = -2.3f },
            new Spot { Id = "bow", X = 114f, Y = 9f, Scale = 0.6f, Rotation = 2.2f }
        };

        // Акт III: новых афиш нет — переиспользуем существующие листы.
        // Ледовый дворец: заказчик, тень, голос зала.
        static readonly Spot[] IceSpots =
        {
            new Spot { Id = "workshop", X = 30f, Y = 9.4f, Scale = 0.62f, Rotation = 1.3f },
            new Spot { Id = "shadow", X = 63f, Y = 9.1f, Scale = 0.6f, Rotation = -2.1f },
            new Spot { Id = "voice", X = 121f, Y = 9.3f, Scale = 0.6f, Rotation = 2.4f }
        };

        // Кабинет: заказ на стене режиссёра и пустой зал.
        static readonly Spot[] CabinetSpots =
        {
            new Spot { Id = "workshop", X = 20f, Y = 9.2f, Scale = 0.6f, Rotation = -1.4f },
            new Spot { Id = "voice", X = 45f, Y = 8.9f, Scale = 0.58f, Rotation = 1.8f }
        };

        public static void Create(LevelRuntime rt)
        {
            Spot[] spots;
            switch (rt.Def.Id)
            {
                case "foyer":
                    spots = FoyerSpots;
                    break;
                case "opera":
                    spots = OperaSpots;
                    break;
                case "circus":
                    spots = CircusSpots;
                    break;
                case "ice":
                    spots = IceSpots;
                    break;
                case "cabinet":
                    spots = CabinetSpots;
                    break;
                default:
                    return;
            }

            var go = new GameObject("PosterWall");
            go.transform.SetParent(rt.Root, false);
            var wall = go.AddComponent<PosterWall>();

            for (int i = 0; i < spots.Length; i++)
            {
                Spot spot = spots[i];
                if (spot.Id == "workshop" && !GameSession.BonnieDefeated)
                {
                    // Афиша Акта II появляется только после финала акта I.
                    continue;
                }

                if (spot.Id == "voice" && !GameSession.TrialCleared)
                {
                    // Афиша voice — по триггеру после испытания (И6.2).
                    continue;
                }

                wall.PlacePoster(spot);
                wall.PlaceStamps(spot);

                // Точка чтения: герой подходит под афишей и по E узнаёт её историю.
                float groundY = FindFloorY(rt, spot.X);
                PosterReader.Create(rt.Root, new Vector2(spot.X, groundY), spot.Id);
            }
        }

        static float FindFloorY(LevelRuntime rt, float worldX)
        {
            int col = Mathf.Clamp(Mathf.FloorToInt(worldX), 0, rt.Width - 1);
            for (int row = 0; row < rt.Height; row++)
            {
                if (rt.Cell(col, row) == '#')
                {
                    return rt.Height - 1 - row;
                }
            }

            return 4f;
        }

        void PlaceStamps(Spot spot)
        {
            if (spot.Id == "box13" && GameSession.Box13Found)
            {
                AddStamp("stamp_occupied", spot, new Vector2(-0.42f, 0.08f), 0.52f, 12f);
            }

            if (spot.Id == "workshop" && GameSession.PuppeteerRevealed)
            {
                AddStamp("stamp_director", spot, new Vector2(0.1f, -0.22f), 0.58f, -7f);
            }
        }

        void AddStamp(string stampId, Spot spot, Vector2 offset, float scale, float rotation)
        {
            Sprite sprite = Art.Get("trophies/" + stampId, P.Center);
            if (sprite == Art.Missing)
            {
                return;
            }

            var sr = Util.NewRenderer("Stamp_" + stampId + "_" + spot.Id, transform, Sorting.BackdropMid + 8);
            sr.sprite = sprite;
            sr.color = new Color(1f, 1f, 1f, 0.92f);
            sr.transform.position = new Vector3(spot.X + offset.x, spot.Y + offset.y, 0f);
            sr.transform.localScale = new Vector3(scale, scale, 1f);
            sr.transform.localRotation = Quaternion.Euler(0f, 0f, spot.Rotation * 0.4f + rotation);
        }

        void PlacePoster(Spot spot)
        {
            var sr = Util.NewRenderer("Poster_" + spot.Id, transform, Sorting.BackdropMid + 6);
            string basePath = "posters/" + spot.Id;
            string path = (spot.Id == "kris" || spot.Id == "bonnie") ? basePath + "_torn" : basePath;
            Sprite poster = Art.Get(path, P.Center);
            if (poster == Art.Missing)
            {
                poster = Art.Get(basePath, P.Center);
            }

            if (poster == Art.Missing)
            {
                // Заглушка до генерации арта: выцветший лист пергамента.
                sr.sprite = Art.Solid;
                sr.color = new Color(0.72f, 0.64f, 0.5f, 0.55f);
            }
            else
            {
                sr.sprite = poster;
                sr.color = new Color(0.86f, 0.82f, 0.75f, 0.92f);
            }

            sr.transform.position = new Vector3(spot.X, spot.Y, 0f);
            sr.transform.localScale = new Vector3(spot.Scale, spot.Scale, 1f);
            sr.transform.localRotation = Quaternion.Euler(0f, 0f, spot.Rotation);
        }
    }
}
