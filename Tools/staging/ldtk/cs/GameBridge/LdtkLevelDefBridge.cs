// Unity bridge: copies staged LDtk data into the game's existing LevelDef.
// This is the only file in the prototype that references the game assembly.
// Integration: copy to Assets/Game/Scripts/Level/ (same assembly as LevelDef).
using Puppeteers.LDtk;

namespace Puppeteers
{
    public static class LdtkLevelDefBridge
    {
        /// <summary>Fills an existing LevelDef so the current ASCII fallback path keeps working.</summary>
        public static void Fill(LevelDef def, LdtkLevel level)
        {
            LdtkLevelDefData data = LdtkAsciiAdapter.BuildLevelDefData(level);
            def.Id = data.Id;
            def.NameKey = data.NameKey;
            def.NextLevel = data.NextLevel;
            def.Background = data.Background;
            def.CameraSize = data.CameraSize;
            def.Rows = data.Rows;
            def.Width = data.Width;
            def.Height = data.Height;
            def.SourceName = "ldtk:" + data.Id;
        }

        public static LevelDef Create(LdtkLevel level)
        {
            var def = new LevelDef();
            Fill(def, level);
            return def;
        }
    }
}
