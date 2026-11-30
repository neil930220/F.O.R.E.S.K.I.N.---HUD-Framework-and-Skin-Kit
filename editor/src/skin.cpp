#include "skin.h"
#include <cstdio>
#include <cctype>
#include <cstdlib>

static std::string Trim(const std::string &s)
{
	size_t a = 0, b = s.size();
	while (a < b && isspace((unsigned char)s[a])) a++;
	while (b > a && isspace((unsigned char)s[b - 1])) b--;
	return s.substr(a, b - a);
}

bool IniEquals(const std::string &a, const std::string &b)
{
	if (a.size() != b.size()) return false;
	for (size_t i = 0; i < a.size(); i++)
		if (tolower((unsigned char)a[i]) != tolower((unsigned char)b[i])) return false;
	return true;
}

bool SkinFile::Load(const std::string &p)
{
	path = p;
	lines.clear();
	loaded = false;
	crlf = false;
	FILE *f = fopen(p.c_str(), "rb");
	if (!f) return false;
	std::string data;
	char buf[4096];
	size_t n;
	while ((n = fread(buf, 1, sizeof(buf), f)) > 0) data.append(buf, n);
	fclose(f);
	if (data.size() >= 3 && (unsigned char)data[0] == 0xEF && (unsigned char)data[1] == 0xBB && (unsigned char)data[2] == 0xBF)
		data.erase(0, 3);
	crlf = data.find("\r\n") != std::string::npos;

	std::string section;
	size_t pos = 0;
	while (pos <= data.size())
	{
		size_t end = data.find('\n', pos);
		if (end == std::string::npos) end = data.size();
		std::string raw = data.substr(pos, end - pos);
		if (!raw.empty() && raw.back() == '\r') raw.pop_back();
		IniLine line;
		line.raw = raw;
		std::string t = Trim(raw);
		if (!t.empty() && t[0] == '[' && t.back() == ']')
		{
			section = Trim(t.substr(1, t.size() - 2));
			line.kind = IniLine::kSection;
			line.section = section;
		}
		else if (!t.empty() && t[0] != ';' && t[0] != '#' && t.find('=') != std::string::npos)
		{
			size_t eq = t.find('=');
			line.kind = IniLine::kKey;
			line.section = section;
			line.key = Trim(t.substr(0, eq));
			line.value = Trim(t.substr(eq + 1));
		}
		else
			line.section = section;
		if (!(end == data.size() && raw.empty() && pos == data.size()))
			lines.push_back(line);
		if (end == data.size()) break;
		pos = end + 1;
	}
	loaded = true;
	return true;
}

std::string SkinFile::Get(const std::string &section, const std::string &key) const
{
	for (const IniLine &l : lines)
		if (l.kind == IniLine::kKey && IniEquals(l.section, section) && IniEquals(l.key, key))
			return l.value;
	return std::string();
}

void SkinFile::BuildWidgets(std::vector<WidgetInfo> &out) const
{
	out.clear();
	for (const IniLine &l : lines)
	{
		if (l.kind != IniLine::kSection) continue;
		std::string type = Get(l.section, "Widget");
		if (type.empty()) continue;
		bool dup = false;
		for (const WidgetInfo &w : out)
			if (IniEquals(w.name, l.section)) dup = true;
		if (dup) continue;
		WidgetInfo w;
		w.name = l.section;
		w.type = type;
		w.parent = Get(l.section, "Parent");
		w.enabled = Get(l.section, "Enabled") != "0";
		for (const IniLine &k : lines)
			if (k.kind == IniLine::kKey && IniEquals(k.section, l.section))
				w.keys.emplace_back(k.key, k.value);
		out.push_back(w);
	}
	for (size_t i = 0; i < out.size(); i++)
	{
		if (out[i].parent.empty()) continue;
		for (size_t j = 0; j < i; j++)
			if (IniEquals(out[j].name, out[i].parent))
			{
				out[i].parentIndex = (int)j;
				out[i].depth = out[j].depth + 1;
				break;
			}
	}
}

std::string ReadIniValue(const std::string &path, const std::string &section, const std::string &key)
{
	SkinFile f;
	if (!f.Load(path)) return std::string();
	return f.Get(section, key);
}

void SkinFile::Set(const std::string &section, const std::string &key, const std::string &value)
{
	int secStart = -1, secEnd = (int)lines.size();
	for (int i = 0; i < (int)lines.size(); i++)
	{
		if (lines[i].kind != IniLine::kSection) continue;
		if (secStart >= 0)
		{
			secEnd = i;
			break;
		}
		if (IniEquals(lines[i].section, section)) secStart = i;
	}
	if (secStart < 0)
	{
		IniLine blank;
		blank.section = section;
		if (!lines.empty() && !lines.back().raw.empty()) lines.push_back(blank);
		IniLine head;
		head.kind = IniLine::kSection;
		head.section = section;
		head.raw = "[" + section + "]";
		lines.push_back(head);
		IniLine kv;
		kv.kind = IniLine::kKey;
		kv.section = section;
		kv.key = key;
		kv.value = value;
		kv.raw = key + "=" + value;
		lines.push_back(kv);
		return;
	}
	int lastKey = secStart;
	for (int i = secStart + 1; i < secEnd; i++)
	{
		if (lines[i].kind != IniLine::kKey) continue;
		lastKey = i;
		if (IniEquals(lines[i].key, key))
		{
			size_t eq = lines[i].raw.find('=');
			lines[i].raw = lines[i].raw.substr(0, eq + 1) + value;
			lines[i].value = value;
			return;
		}
	}
	IniLine kv;
	kv.kind = IniLine::kKey;
	kv.section = lines[secStart].section;
	kv.key = key;
	kv.value = value;
	kv.raw = key + "=" + value;
	lines.insert(lines.begin() + lastKey + 1, kv);
}

std::string SkinFile::Serialize() const
{
	const char *eol = crlf ? "\r\n" : "\n";
	std::string out;
	for (const IniLine &l : lines)
	{
		out += l.raw;
		out += eol;
	}
	return out;
}

bool SkinFile::Save(std::string &error) const
{
	if (!WriteWholeFile(path, Serialize()))
	{
		error = "Cannot write " + path;
		return false;
	}
	return true;
}

bool IsPlainNumber(const std::string &s)
{
	std::string t = Trim(s);
	if (t.empty()) return false;
	char *end = nullptr;
	strtod(t.c_str(), &end);
	return end && *end == 0;
}

bool ReadWholeFile(const std::string &path, std::string &out)
{
	out.clear();
	FILE *f = fopen(path.c_str(), "rb");
	if (!f) return false;
	char buf[4096];
	size_t n;
	while ((n = fread(buf, 1, sizeof(buf), f)) > 0) out.append(buf, n);
	fclose(f);
	return true;
}

bool WriteWholeFile(const std::string &path, const std::string &data)
{
	FILE *f = fopen(path.c_str(), "wb");
	if (!f) return false;
	size_t n = fwrite(data.data(), 1, data.size(), f);
	bool ok = fclose(f) == 0 && n == data.size();
	return ok;
}
