using UnityEngine;

namespace Puppeteers
{
    /// <summary>
    /// Секрет «Тень за софитами» (идея агента): если погасить все интерактивные софиты уровня,
    /// из темноты выходит теневой мини-босс. Награда — души; флаг сохраняется.
    /// </summary>
    public static class ShadowSecret
    {
        static bool spawned;

        /// <summary>Сброс при загрузке нового уровня.</summary>
        public static void BeginLevel()
        {
            spawned = false;
        }

        /// <summary>Вызывается после переключения софита.</summary>
        public static void Check()
        {
            if (spawned || GameSession.ShadowDefeated)
            {
                return;
            }

            SpotlightProp[] spots = Object.FindObjectsByType<SpotlightProp>(FindObjectsSortMode.None);
            if (spots.Length == 0)
            {
                return;
            }

            for (int i = 0; i < spots.Length; i++)
            {
                if (spots[i] != null && spots[i].State != 2)
                {
                    return;
                }
            }

            PlayerController player = Game.Player;
            if (player == null || Game.Ctx == null || Game.Ctx.Level == null)
            {
                return;
            }

            spawned = true;
            Vector2 floor = player.transform.position + new Vector3(player.Facing * 5f, 0f);
            BossPuppet shadow = BossPuppet.Spawn(Game.Ctx.Level.Root, floor, "boss.shadow");
            Game.Ctx.Level.AddEnemy(shadow);

            Vfx.Flash(new Color(0.12f, 0.1f, 0.16f, 1f), 0.5f);
            Vfx.Glow(floor + new Vector2(0f, 1.2f), 4.5f, new Color(0.5f, 0.55f, 0.8f), 0.8f);
            GameAudio.Play(Sfx.Alert, 1f);

            if (Game.Hud != null)
            {
                Game.Hud.Popup("popup.shadow");
            }
        }
    }
}
