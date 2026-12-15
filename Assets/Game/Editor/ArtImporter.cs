using UnityEditor;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Настройки импорта для плейсхолдер-арта (и любого будущего рисованного арта в той же папке):
    /// Sprite, PPU 256, без сжатия, без мип-мапов, Repeat для тайлящихся текстур.
    /// </summary>
    public class ArtImporter : AssetPostprocessor
    {
        const string ArtRoot = "/Resources/Art/";
        const float Ppu = 256f;

        static readonly string[] TilingNames = { "plank", "wall", "curtain", "backdrop", "seats", "rope" };

        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').Contains(ArtRoot))
            {
                return;
            }

            var importer = assetImporter as TextureImporter;
            if (importer == null)
            {
                return;
            }

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = Ppu;
            importer.filterMode = FilterMode.Bilinear;
            importer.mipmapEnabled = false;
            importer.alphaIsTransparency = true;
            importer.textureCompression = TextureImporterCompression.Uncompressed;

            // Phase 4: широкие фоны 3072×1152 (оригинал 2048 + зеркальные поля) нельзя резать до 2048:
            // при 2048×768 теряется треть горизонтальной детализации. Остальной арт — как раньше.
            string fileName = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            importer.maxTextureSize = fileName.EndsWith("_wide") ? 4096 : 2048;
            if (fileName.EndsWith("_wide"))
            {
                // Windows/Standalone — основной билд: не даём платформенному оверрайду урезать 3072→2048.
                TextureImporterPlatformSettings standalone = importer.GetPlatformTextureSettings("Standalone");
                standalone.overridden = true;
                standalone.maxTextureSize = 4096;
                importer.SetPlatformTextureSettings(standalone);
            }

            // Wrap Mode = Repeat для тайлов выставляется в рантайме (Art.Get) — так меньше
            // зависимость от версии API импортёра.
            bool tiling = false;
            for (int i = 0; i < TilingNames.Length; i++)
            {
                if (fileName == TilingNames[i])
                {
                    tiling = true;
                    break;
                }
            }

            if (tiling && importer.maxTextureSize < 1024)
            {
                importer.maxTextureSize = 1024;
            }
        }
    }
}
