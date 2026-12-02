// Minimal dependency-free JSON parser used by the LDtk loader prototype.
// Kept Unity-compatible: no System.Text.Json, no Newtonsoft, C# 9 language level.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Puppeteers.LDtk
{
    public enum LdtkJsonType
    {
        Null,
        Bool,
        Number,
        String,
        Array,
        Object
    }

    /// <summary>One JSON value. Objects preserve insertion order (LDtk files are human-edited).</summary>
    public sealed class LdtkJson
    {
        public LdtkJsonType Type;
        public bool BoolValue;
        public double NumberValue;
        public string StringValue;
        public List<LdtkJson> Array;
        public Dictionary<string, LdtkJson> Object;

        public bool IsNull
        {
            get { return Type == LdtkJsonType.Null; }
        }

        public int Count
        {
            get { return Array != null ? Array.Count : Object != null ? Object.Count : 0; }
        }

        public LdtkJson this[string key]
        {
            get
            {
                LdtkJson value;
                if (Object != null && Object.TryGetValue(key, out value))
                {
                    return value;
                }

                return Null;
            }
        }

        public LdtkJson this[int index]
        {
            get
            {
                if (Array != null && index >= 0 && index < Array.Count)
                {
                    return Array[index];
                }

                return Null;
            }
        }

        public static readonly LdtkJson Null = new LdtkJson { Type = LdtkJsonType.Null };

        public string AsString(string fallback = "")
        {
            return Type == LdtkJsonType.String ? StringValue : fallback;
        }

        public int AsInt(int fallback = 0)
        {
            return Type == LdtkJsonType.Number ? (int)NumberValue : fallback;
        }

        public float AsFloat(float fallback = 0f)
        {
            return Type == LdtkJsonType.Number ? (float)NumberValue : fallback;
        }

        public bool AsBool(bool fallback = false)
        {
            return Type == LdtkJsonType.Bool ? BoolValue : fallback;
        }

        public List<LdtkJson> AsArray()
        {
            return Array ?? new List<LdtkJson>();
        }

        public IEnumerable<LdtkJson> Items(string key)
        {
            return this[key].AsArray();
        }

        public override string ToString()
        {
            switch (Type)
            {
                case LdtkJsonType.Null:
                    return "null";
                case LdtkJsonType.Bool:
                    return BoolValue ? "true" : "false";
                case LdtkJsonType.Number:
                    return NumberValue.ToString(CultureInfo.InvariantCulture);
                case LdtkJsonType.String:
                    return StringValue;
                case LdtkJsonType.Array:
                    return "[" + Array.Count + " items]";
                default:
                    return "{" + Object.Count + " keys}";
            }
        }
    }

    public sealed class LdtkJsonParser
    {
        readonly string text;
        int pos;

        LdtkJsonParser(string text)
        {
            this.text = text;
        }

        public static LdtkJson Parse(string json)
        {
            if (json == null)
            {
                throw new ArgumentNullException("json");
            }

            var parser = new LdtkJsonParser(json);
            parser.SkipWhitespace();
            LdtkJson value = parser.ParseValue();
            parser.SkipWhitespace();
            if (parser.pos < parser.text.Length)
            {
                throw parser.Error("trailing characters after JSON value");
            }

            return value;
        }

        LdtkJson ParseValue()
        {
            if (pos >= text.Length)
            {
                throw Error("unexpected end of JSON");
            }

            char c = text[pos];
            switch (c)
            {
                case '{':
                    return ParseObject();
                case '[':
                    return ParseArray();
                case '"':
                    return new LdtkJson { Type = LdtkJsonType.String, StringValue = ParseString() };
                case 't':
                    Expect("true");
                    return new LdtkJson { Type = LdtkJsonType.Bool, BoolValue = true };
                case 'f':
                    Expect("false");
                    return new LdtkJson { Type = LdtkJsonType.Bool, BoolValue = false };
                case 'n':
                    Expect("null");
                    return LdtkJson.Null;
                default:
                    return ParseNumber();
            }
        }

        LdtkJson ParseObject()
        {
            var result = new LdtkJson
            {
                Type = LdtkJsonType.Object,
                Object = new Dictionary<string, LdtkJson>()
            };
            pos++; // {
            SkipWhitespace();
            if (Peek('}'))
            {
                pos++;
                return result;
            }

            while (true)
            {
                SkipWhitespace();
                string key = ParseString();
                SkipWhitespace();
                Expect(":");
                SkipWhitespace();
                result.Object[key] = ParseValue();
                SkipWhitespace();
                if (Peek(','))
                {
                    pos++;
                    continue;
                }

                Expect("}");
                return result;
            }
        }

        LdtkJson ParseArray()
        {
            var result = new LdtkJson { Type = LdtkJsonType.Array, Array = new List<LdtkJson>() };
            pos++; // [
            SkipWhitespace();
            if (Peek(']'))
            {
                pos++;
                return result;
            }

            while (true)
            {
                SkipWhitespace();
                result.Array.Add(ParseValue());
                SkipWhitespace();
                if (Peek(','))
                {
                    pos++;
                    continue;
                }

                Expect("]");
                return result;
            }
        }

        string ParseString()
        {
            Expect("\"");
            var sb = new StringBuilder();
            while (pos < text.Length)
            {
                char c = text[pos++];
                if (c == '"')
                {
                    return sb.ToString();
                }

                if (c != '\\')
                {
                    sb.Append(c);
                    continue;
                }

                if (pos >= text.Length)
                {
                    throw Error("unterminated string escape");
                }

                char esc = text[pos++];
                switch (esc)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u':
                        if (pos + 4 > text.Length)
                        {
                            throw Error("truncated \\u escape");
                        }

                        string hex = text.Substring(pos, 4);
                        pos += 4;
                        int code;
                        if (!int.TryParse(hex, NumberStyles.HexNumber, CultureInfo.InvariantCulture, out code))
                        {
                            throw Error("bad \\u escape " + hex);
                        }

                        sb.Append((char)code);
                        break;
                    default:
                        throw Error("bad escape \\" + esc);
                }
            }

            throw Error("unterminated string");
        }

        LdtkJson ParseNumber()
        {
            int start = pos;
            while (pos < text.Length)
            {
                char c = text[pos];
                if ((c >= '0' && c <= '9') || c == '-' || c == '+' || c == '.' || c == 'e' || c == 'E')
                {
                    pos++;
                    continue;
                }

                break;
            }

            string raw = text.Substring(start, pos - start);
            double value;
            if (!double.TryParse(raw, NumberStyles.Float, CultureInfo.InvariantCulture, out value))
            {
                throw Error("bad number " + raw);
            }

            return new LdtkJson { Type = LdtkJsonType.Number, NumberValue = value };
        }

        void Expect(string token)
        {
            if (pos + token.Length > text.Length || string.CompareOrdinal(text, pos, token, 0, token.Length) != 0)
            {
                throw Error("expected \"" + token + "\"");
            }

            pos += token.Length;
        }

        bool Peek(char c)
        {
            return pos < text.Length && text[pos] == c;
        }

        void SkipWhitespace()
        {
            while (pos < text.Length)
            {
                char c = text[pos];
                if (c == ' ' || c == '\t' || c == '\r' || c == '\n')
                {
                    pos++;
                    continue;
                }

                break;
            }
        }

        FormatException Error(string message)
        {
            return new FormatException("LDtk JSON: " + message + " at offset " + pos);
        }
    }
}
