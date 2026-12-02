using UnityEditor;
using UnityEngine;

namespace Puppeteers.EditorTools
{
    /// <summary>
    /// Настройки импорта музыки: PCM без сжатия, чтобы петли не щёлкали на стыке.
    /// Unity по умолчанию жмёт в Vorbis — у него есть padding, ломающий сэмпл-точный луп.
    /// </summary>
    public class MusicImportSettings : AssetPostprocessor
    {
        void OnPreprocessAudio()
        {
            if (!assetPath.Replace('\\', '/').Contains("Audio/Music/"))
            {
                return;
            }

            var importer = (AudioImporter)assetImporter;
            AudioImporterSampleSettings settings = importer.defaultSampleSettings;
            settings.loadType = AudioClipLoadType.DecompressOnLoad;
            settings.compressionFormat = AudioCompressionFormat.PCM;
            settings.quality = 1f;
            settings.preloadAudioData = false;
            importer.defaultSampleSettings = settings;
            importer.forceToMono = false;
        }
    }
}
