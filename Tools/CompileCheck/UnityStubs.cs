// Минимальные стабы UnityEngine для компиляционной проверки проекта без установленной Unity.
// НЕ входит в сборку игры (лежит в Tools/, не в Assets/).
using System;
using System.Collections;
using System.Collections.Generic;

namespace UnityEngine
{
    public class Object
    {
        public string name;
        public static void Destroy(Object o) { }
        public static void Destroy(Object o, float t) { }
        public static void DestroyImmediate(Object o) { }
        public static void DontDestroyOnLoad(Object o) { }
        public static bool operator ==(Object a, Object b) => ReferenceEquals(a, b);
        public static bool operator !=(Object a, Object b) => !ReferenceEquals(a, b);
        public override bool Equals(object o) => ReferenceEquals(this, o);
        public override int GetHashCode() => base.GetHashCode();
        public static implicit operator bool(Object o) => !ReferenceEquals(o, null);
    }

    public class Component : Object
    {
        public Transform transform;
        public GameObject gameObject;
        public T GetComponent<T>() => default(T);
        public T GetComponentInChildren<T>() => default(T);
        public T GetComponentInChildren<T>(bool includeInactive) => default(T);
        public T GetComponentInParent<T>() => default(T);
        public T[] GetComponentsInChildren<T>() => new T[0];
        public T[] GetComponentsInChildren<T>(bool includeInactive) => new T[0];
        public T AddComponent<T>() where T : Component => default(T);
    }

    public class Behaviour : Component
    {
        public bool enabled = true;
        public bool isActiveAndEnabled = true;
    }

    public class GameObject : Object
    {
        public int layer;
        public string tag;
        public Transform transform = new Transform();
        public bool activeSelf = true;
        public GameObject() { }
        public GameObject(string n) { name = n; }
        public T AddComponent<T>() where T : Component => default(T);
        public T GetComponent<T>() => default(T);
        public void SetActive(bool v) { }
    }

    public class Transform : Component
    {
        public Vector3 position;
        public Vector3 localPosition;
        public Vector3 localScale;
        public Vector3 localEulerAngles;
        public Vector3 eulerAngles;
        public Quaternion rotation;
        public Quaternion localRotation;
        public Transform parent;
        public int childCount;
        public void SetParent(Transform p) { }
        public void SetParent(Transform p, bool worldPositionStays) { }
        public Transform GetChild(int i) => this;
        public void SetAsLastSibling() { }
    }

    public class MonoBehaviour : Behaviour
    {
        public Coroutine StartCoroutine(IEnumerator routine) => new Coroutine();
        public void StopCoroutine(IEnumerator routine) { }
        public void StopAllCoroutines() { }
    }

    public class Coroutine { }

    public class WaitForSeconds : IEnumerator
    {
        public WaitForSeconds(float t) { }
        public object Current => null;
        public bool MoveNext() => false;
        public void Reset() { }
    }

    public class WaitForSecondsRealtime : IEnumerator
    {
        public WaitForSecondsRealtime(float t) { }
        public object Current => null;
        public bool MoveNext() => false;
        public void Reset() { }
    }

    public struct Vector2
    {
        public float x, y;
        public Vector2(float x, float y) { this.x = x; this.y = y; }
        public float magnitude => (float)Math.Sqrt(x * x + y * y);
        public float sqrMagnitude => x * x + y * y;
        public Vector2 normalized
        {
            get
            {
                float m = magnitude;
                return m > 0.000001f ? new Vector2(x / m, y / m) : zero;
            }
        }

        public static Vector2 zero => new Vector2(0, 0);
        public static Vector2 one => new Vector2(1, 1);
        public static Vector2 up => new Vector2(0, 1);
        public static Vector2 down => new Vector2(0, -1);
        public static Vector2 left => new Vector2(-1, 0);
        public static Vector2 right => new Vector2(1, 0);
        public static float Distance(Vector2 a, Vector2 b) => (a - b).magnitude;
        public static Vector2 Lerp(Vector2 a, Vector2 b, float t) => new Vector2(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t);
        public static Vector2 ClampMagnitude(Vector2 v, float max) => v.magnitude > max ? v.normalized * max : v;
        public static Vector2 operator +(Vector2 a, Vector2 b) => new Vector2(a.x + b.x, a.y + b.y);
        public static Vector2 operator -(Vector2 a, Vector2 b) => new Vector2(a.x - b.x, a.y - b.y);
        public static Vector2 operator -(Vector2 a) => new Vector2(-a.x, -a.y);
        public static Vector2 operator *(Vector2 a, float b) => new Vector2(a.x * b, a.y * b);
        public static Vector2 operator *(float b, Vector2 a) => new Vector2(a.x * b, a.y * b);
        public static Vector2 operator /(Vector2 a, float b) => new Vector2(a.x / b, a.y / b);
        public static implicit operator Vector3(Vector2 v) => new Vector3(v.x, v.y, 0);
    }

    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
        public Vector3(float x, float y) { this.x = x; this.y = y; this.z = 0; }
        public float magnitude => 0f;
        public Vector3 normalized => this;
        public static Vector3 zero => new Vector3(0, 0, 0);
        public static Vector3 one => new Vector3(1, 1, 1);
        public static Vector3 up => new Vector3(0, 1, 0);
        public static Vector3 down => new Vector3(0, -1, 0);
        public static Vector3 right => new Vector3(1, 0, 0);
        public static Vector3 forward => new Vector3(0, 0, 1);
        public static Vector3 SmoothDamp(Vector3 c, Vector3 t, ref Vector3 v, float s, float m, float dt) => c;
        public static Vector3 operator +(Vector3 a, Vector3 b) => a;
        public static Vector3 operator -(Vector3 a, Vector3 b) => a;
        public static Vector3 operator *(Vector3 a, float b) => a;
        public static Vector3 operator *(float b, Vector3 a) => a;
        public static Vector3 operator /(Vector3 a, float b) => a;
        public static implicit operator Vector2(Vector3 v) => new Vector2(v.x, v.y);
    }

    public struct Quaternion
    {
        public static Quaternion identity => new Quaternion();
        public static Quaternion Euler(float x, float y, float z) => new Quaternion();
        public static Quaternion Euler(Vector3 v) => new Quaternion();
    }

    public struct Color
    {
        public float r, g, b, a;
        public Color(float r, float g, float b) { this.r = r; this.g = g; this.b = b; this.a = 1f; }
        public Color(float r, float g, float b, float a) { this.r = r; this.g = g; this.b = b; this.a = a; }
        public static Color white => new Color(1, 1, 1);
        public static Color black => new Color(0, 0, 0);
        public static Color clear => new Color(0, 0, 0, 0);
        public static Color magenta => new Color(1, 0, 1);
        public static Color red => new Color(1, 0, 0);
        public static Color cyan => new Color(0, 1, 1);
        public static Color yellow => new Color(1, 1, 0);
        public static Color Lerp(Color a, Color b, float t) => a;
    }

    public struct Color32
    {
        public byte r, g, b, a;
        public Color32(byte r, byte g, byte b, byte a) { this.r = r; this.g = g; this.b = b; this.a = a; }
        public static implicit operator Color32(Color c) => new Color32(0, 0, 0, 0);
        public static implicit operator Color(Color32 c) => new Color(0, 0, 0, 0);
    }

    public struct Rect
    {
        public float x, y, width, height;
        public Rect(float x, float y, float w, float h) { this.x = x; this.y = y; width = w; height = h; }
    }

    public class RectOffset
    {
        public RectOffset() { }
        public RectOffset(int l, int r, int t, int b) { }
    }

    public struct Bounds
    {
        public Vector3 center;
        public Vector3 size;
        public Bounds(Vector3 c, Vector3 s) { center = c; size = s; }
        public Vector3 min => center;
        public Vector3 max => center;
        public Vector3 extents => size;
    }

    public static class Mathf
    {
        public const float PI = 3.14159265f;
        public const float Infinity = float.PositiveInfinity;
        public const float Deg2Rad = 0.0174533f;
        public const float Rad2Deg = 57.2958f;
        public static float Clamp(float v, float a, float b) => v < a ? a : (v > b ? b : v);
        public static int Clamp(int v, int a, int b) => v < a ? a : (v > b ? b : v);
        public static float Clamp01(float v) => v < 0f ? 0f : (v > 1f ? 1f : v);
        public static float Min(float a, float b) => a < b ? a : b;
        public static int Min(int a, int b) => a < b ? a : b;
        public static float Max(float a, float b) => a > b ? a : b;
        public static int Max(int a, int b) => a > b ? a : b;
        public static float Abs(float v) => v < 0f ? -v : v;
        public static int Abs(int v) => v < 0 ? -v : v;
        public static float Sign(float v) => v < 0f ? -1f : 1f;
        public static float Lerp(float a, float b, float t) => a + (b - a) * Clamp01(t);
        public static float LerpAngle(float a, float b, float t) => a + (b - a) * Clamp01(t);
        public static float MoveTowards(float a, float b, float d) => a < b ? Min(a + d, b) : Max(a - d, b);
        public static float SmoothStep(float a, float b, float t) => Lerp(a, b, t * t * (3f - 2f * t));
        public static float Sin(float v) => (float)Math.Sin(v);
        public static float Cos(float v) => (float)Math.Cos(v);
        public static float Sqrt(float v) => (float)Math.Sqrt(v);
        public static float Pow(float a, float b) => (float)Math.Pow(a, b);
        public static float Exp(float v) => (float)Math.Exp(v);
        public static float Round(float v) => (float)Math.Round(v);
        public static float Repeat(float t, float l) => t - (float)Math.Floor(t / l) * l;
        public static int RoundToInt(float v) => (int)Math.Round(v);
        public static int FloorToInt(float v) => (int)Math.Floor(v);
        public static int CeilToInt(float v) => (int)Math.Ceiling(v);
        public static float PerlinNoise(float x, float y) => 0f;
        public static bool Approximately(float a, float b) => Math.Abs(a - b) < 0.0001f;
    }

    public static class Time
    {
        public static float deltaTime => 0f;
        public static float fixedDeltaTime { get; set; }
        public static float unscaledDeltaTime => 0f;
        public static float unscaledTime => 0f;
        public static float time => 0f;
        public static float timeScale { get; set; }
    }

    public static class Random
    {
        public static void InitState(int seed) { }
        public static float Range(float a, float b) => a;
        public static int Range(int a, int b) => a;
        public static float value => 0f;
    }

    public static class Debug
    {
        public static void Log(object o) { }
        public static void LogWarning(object o) { }
        public static void LogError(object o) { }
    }

    public enum LogType { Error, Assert, Warning, Log, Exception }

    public delegate void LogCallback(string condition, string stackTrace, LogType type);

    public static class Application
    {
        public static int targetFrameRate { get; set; }
        public static SystemLanguage systemLanguage => SystemLanguage.English;
        public static void Quit() { }
        public static bool isPlaying => false;
        public static bool isBatchMode => false;
        public static event LogCallback logMessageReceived;
    }

    public static class Screen
    {
        public static int width => 1920;
        public static int height => 1080;
    }

    public static class QualitySettings
    {
        public static int vSyncCount { get; set; }
    }

    public static class PlayerPrefs
    {
        public static int GetInt(string k, int d) => d;
        public static void SetInt(string k, int v) { }
        public static float GetFloat(string k, float d) => d;
        public static void SetFloat(string k, float v) { }
        public static void Save() { }
    }

    public static class Resources
    {
        public static T Load<T>(string path) where T : Object => default(T);
        public static T[] LoadAll<T>(string path) where T : Object => new T[0];
        public static T GetBuiltinResource<T>(string path) where T : Object => default(T);
    }

    public static class Input
    {
        public static bool GetKey(KeyCode k) => false;
        public static bool GetKeyDown(KeyCode k) => false;
        public static bool GetKeyUp(KeyCode k) => false;
        public static bool anyKeyDown => false;
        public static bool anyKey => false;
    }

    public enum KeyCode
    {
        None, A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z,
        Space, Escape, LeftShift, RightShift, LeftArrow, RightArrow, UpArrow, DownArrow,
        F1, F2, F3, F4, F5, Mouse0, Mouse1, Mouse2
    }

    public enum SystemLanguage { English, Russian, Ukrainian, Belarusian, German, French, Spanish }

    public enum TextAnchor { UpperLeft, UpperCenter, UpperRight, MiddleLeft, MiddleCenter, MiddleRight, LowerLeft, LowerCenter, LowerRight }

    public enum ScaleMode { StretchToFill, ScaleAndCrop, ScaleToFit }

    public enum SpriteDrawMode { Simple, Sliced, Tiled }

    public enum SpriteTileMode { Continuous, Adaptive }

    public enum SpriteMeshType { FullRect, Tight }

    public enum FilterMode { Point, Bilinear, Trilinear }

    public enum TextureWrapMode { Repeat, Clamp, Mirror }

    public enum TextureFormat { RGBA32, ARGB32, RGB24 }

    public enum FullScreenMode { ExclusiveFullScreen, FullScreenWindow, MaximizedWindow, Windowed }

    public enum ColorSpace { Gamma, Linear }

    public enum CameraClearFlags { Skybox, Color, SolidColor, Depth, Nothing }

    public enum RigidbodyInterpolation2D { None, Interpolate, Extrapolate }

    public enum CollisionDetectionMode2D { Discrete, Continuous }

    public enum RigidbodyType2D { Dynamic, Kinematic, Static }

    public enum RuntimeInitializeLoadType { AfterSceneLoad, BeforeSceneLoad, BeforeSplashScreen, SubsystemRegistration }

    public class Camera : Behaviour
    {
        public static Camera main => null;
        public bool orthographic;
        public float orthographicSize;
        public float aspect = 1.777f;
        public Color backgroundColor;
        public CameraClearFlags clearFlags;
        public float nearClipPlane;
        public float farClipPlane;
        public float depth;
    }

    public class Sprite : Object
    {
        public Texture2D texture;
        public static Sprite Create(Texture2D tex, Rect rect, Vector2 pivot, float ppu) => new Sprite();
        public static Sprite Create(Texture2D tex, Rect rect, Vector2 pivot, float ppu, uint extrude, SpriteMeshType meshType) => new Sprite();
    }

    public class Texture : Object { }

    public class TextAsset : Object
    {
        public string text;
        public byte[] bytes;
    }

    public class Texture2D : Texture
    {
        public int width;
        public int height;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public Texture2D(int w, int h) { width = w; height = h; }
        public Texture2D(int w, int h, TextureFormat f, bool mip) { width = w; height = h; }
        public void SetPixel(int x, int y, Color c) { }
        public void SetPixels32(Color32[] px) { }
        public void Apply() { }
        public void Apply(bool updateMipmaps, bool makeNoLongerReadable) { }
        public static Texture2D whiteTexture => null;
    }

    public class Shader : Object
    {
        public static Shader Find(string name) => null;
    }

    public class Material : Object
    {
        public int renderQueue;
        public Material(Shader s) { }
        public void SetInt(string n, int v) { }
        public void SetFloat(string n, float v) { }
        public void EnableKeyword(string k) { }
        public void DisableKeyword(string k) { }
    }

    public class Renderer : Component
    {
        public bool enabled;
        public Material sharedMaterial;
        public Material material;
        public int sortingOrder;
    }

    public class SpriteRenderer : Renderer
    {
        public Sprite sprite;
        public Color color;
        public SpriteDrawMode drawMode;
        public SpriteTileMode tileMode;
        public Vector2 size;
        public bool flipX;
    }

    public class Collider2D : Behaviour
    {
        public Bounds bounds;
        public bool usedByEffector;
        public Vector2 offset;
        public bool isTrigger;
    }

    public class BoxCollider2D : Collider2D
    {
        public Vector2 size;
    }

    public class CircleCollider2D : Collider2D
    {
        public float radius;
    }

    public class PlatformEffector2D : Behaviour
    {
        public bool useOneWay;
        public bool useSideFriction;
        public bool useSideBounce;
        public float surfaceArc;
        public float rotationalOffset;
    }

    public class Rigidbody2D : Component
    {
        public float gravityScale;
        public bool freezeRotation;
        public RigidbodyInterpolation2D interpolation;
        public CollisionDetectionMode2D collisionDetectionMode;
        public RigidbodyType2D bodyType;
        public Vector2 position;
        public Vector2 linearVelocity;
        public Vector2 velocity;
        public float angularVelocity;
        public bool isKinematic;
    }

    public struct RaycastHit2D
    {
        public Collider2D collider;
        public Vector2 point;
    }

    public static class Physics2D
    {
        public static bool queriesStartInColliders { get; set; }
        public static bool queriesHitTriggers { get; set; }
        public static Collider2D OverlapBox(Vector2 point, Vector2 size, float angle, int mask) => null;
        public static Collider2D[] OverlapBoxAll(Vector2 point, Vector2 size, float angle, int mask) => new Collider2D[0];
        public static Collider2D OverlapCircle(Vector2 point, float radius, int mask) => null;
        public static Collider2D[] OverlapCircleAll(Vector2 point, float radius, int mask) => new Collider2D[0];
        public static RaycastHit2D Raycast(Vector2 origin, Vector2 dir, float dist, int mask) => new RaycastHit2D();
        public static void IgnoreCollision(Collider2D a, Collider2D b, bool ignore) { }
        public static void IgnoreLayerCollision(int a, int b, bool ignore) { }
    }

    public class AudioClip : Object
    {
        public static AudioClip Create(string name, int lengthSamples, int channels, int frequency, bool stream) => new AudioClip();
        public void SetData(float[] data, int offsetSamples) { }
    }

    public class AudioSource : Behaviour
    {
        public AudioClip clip;
        public bool loop;
        public bool playOnAwake;
        public float volume;
        public float spatialBlend;
        public void Play() { }
        public void PlayOneShot(AudioClip clip) { }
        public void PlayOneShot(AudioClip clip, float volumeScale) { }
    }

    public class AudioListener : Behaviour { }

    public class Font : Object
    {
        public Material material;
        public static Font CreateDynamicFontFromOSFont(string name, int size) => null;
        public static Font CreateDynamicFontFromOSFont(string[] names, int size) => null;
    }

    public class GUIStyleState
    {
        public Color textColor;
        public Texture2D background;
    }

    public class GUIStyle
    {
        public Font font;
        public int fontSize;
        public TextAnchor alignment;
        public bool wordWrap;
        public bool richText;
        public GUIStyleState normal = new GUIStyleState();
        public RectOffset padding = new RectOffset();
        public GUIStyle() { }
        public GUIStyle(GUIStyle other) { }
    }

    public static class GUI
    {
        public static Color color;
        public static Matrix4x4 matrix;
        public static int depth;
        public static GUISkin skin;
        public static void Label(Rect r, string text) { }
        public static void Label(Rect r, string text, GUIStyle style) { }
        public static bool Button(Rect r, string text) => false;
        public static bool Button(Rect r, string text, GUIStyle style) => false;
        public static void DrawTexture(Rect r, Texture t) { }
        public static void DrawTexture(Rect r, Texture t, ScaleMode m, bool alphaBlend) { }
    }

    public class GUISkin : Object { }

    public struct Matrix4x4
    {
        public static Matrix4x4 identity => new Matrix4x4();
        public static Matrix4x4 TRS(Vector3 pos, Quaternion q, Vector3 s) => new Matrix4x4();
    }

    public static class ColorUtility
    {
        public static bool TryParseHtmlString(string html, out Color c) { c = new Color(0, 0, 0, 0); return true; }
    }

    public static class Gizmos
    {
        public static Color color;
        public static void DrawWireCube(Vector3 center, Vector3 size) { }
        public static void DrawWireSphere(Vector3 center, float radius) { }
        public static void DrawLine(Vector3 a, Vector3 b) { }
    }

    public class TooltipAttribute : Attribute { public TooltipAttribute(string t) { } }
    public class SerializeField : Attribute { }
    public class HideInInspector : Attribute { }
    [AttributeUsage(AttributeTargets.Class, AllowMultiple = true)]
    public class RequireComponent : Attribute
    {
        public RequireComponent(Type t) { }
        public RequireComponent(Type t, Type t2) { }
        public RequireComponent(Type t, Type t2, Type t3) { }
    }
    public class DefaultExecutionOrder : Attribute { public DefaultExecutionOrder(int order) { } }
    public class RuntimeInitializeOnLoadMethodAttribute : Attribute
    {
        public RuntimeInitializeOnLoadMethodAttribute() { }
        public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType t) { }
    }
    public class SpaceAttribute : Attribute { public SpaceAttribute() { } public SpaceAttribute(float h) { } }
    public class HeaderAttribute : Attribute { public HeaderAttribute(string h) { } }
    public class RangeAttribute : Attribute { public RangeAttribute(float a, float b) { } }
}

namespace UnityEngine.Rendering
{
    public enum BlendMode
    {
        Zero = 0,
        One = 1,
        DstColor = 2,
        SrcColor = 3,
        OneMinusDstColor = 4,
        SrcAlpha = 5,
        OneMinusSrcColor = 6,
        DstAlpha = 7,
        OneMinusDstAlpha = 8,
        SrcAlphaSaturate = 9,
        OneMinusSrcAlpha = 10
    }
}

namespace UnityEngine.SceneManagement
{
    public struct Scene
    {
        public string name;
        public string path;
        public bool IsValid() => true;
    }

    public static class SceneManager
    {
        public static Scene GetActiveScene() => new Scene();
        public static void LoadScene(string name) { }
    }
}
