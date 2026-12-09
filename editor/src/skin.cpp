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

std::string IniIndex::Key(const std::string &section, const std::string &key)
{
	std::string k;
	k.reserve(section.size() + key.size() + 1);
	for (char c : section) k += (char)tolower((unsigned char)c);
	k += '\x1f';
	for (char c : key) k += (char)tolower((unsigned char)c);
	return k;
}

void IniIndex::Build(const SkinFile &f)
{
	kv.clear();
	kv.reserve(f.lines.size());
	for (const IniLine &l : f.lines)
		if (l.kind == IniLine::kKey) kv.emplace(Key(l.section, l.key), l.value);	// the first line wins, as in Get
}

std::string IniIndex::Get(const std::string &section, const std::string &key) const
{
	auto it = kv.find(Key(section, key));
	return it == kv.end() ? std::string() : it->second;
}

bool SkinFile::ReadInto(const std::string &p, int file, bool &crlfOut)
{
	FILE *f = fopen(p.c_str(), "rb");
	if (!f) return false;
	std::string data;
	char buf[4096];
	size_t n;
	while ((n = fread(buf, 1, sizeof(buf), f)) > 0) data.append(buf, n);
	fclose(f);
	if (data.size() >= 3 && (unsigned char)data[0] == 0xEF && (unsigned char)data[1] == 0xBB && (unsigned char)data[2] == 0xBF)
		data.erase(0, 3);
	crlfOut = data.find("\r\n") != std::string::npos;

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
		line.file = file;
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
	return true;
}

bool SkinFile::Load(const std::string &p)
{
	path = p;
	lines.clear();
	paths.clear();
	crlfs.clear();
	saved.clear();
	loaded = false;
	crlf = false;
	if (!ReadInto(p, 0, crlf)) return false;
	paths.push_back(p);
	crlfs.push_back(crlf);
	saved.push_back(Serialize(0));
	loaded = true;
	return true;
}

bool SkinFile::AddFile(const std::string &p)
{
	if (!loaded) return false;
	int file = (int)paths.size();
	bool cr = false;
	if (!ReadInto(p, file, cr)) return false;
	paths.push_back(p);
	crlfs.push_back(cr);
	saved.push_back(Serialize(file));
	return true;
}

std::string SkinFile::Get(const std::string &section, const std::string &key) const
{
	for (const IniLine &l : lines)
		if (l.kind == IniLine::kKey && IniEquals(l.section, section) && IniEquals(l.key, key))
			return l.value;
	return std::string();
}

std::string SkinFile::GetIn(int file, const std::string &section, const std::string &key) const
{
	for (const IniLine &l : lines)
		if (l.file == file && l.kind == IniLine::kKey && IniEquals(l.section, section) && IniEquals(l.key, key))
			return l.value;
	return std::string();
}

int SkinFile::FileOf(const std::string &section) const
{
	for (const IniLine &l : lines)
		if (l.kind == IniLine::kSection && IniEquals(l.section, section)) return l.file;
	return 0;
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
		w.file = l.file;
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
	int n = (int)lines.size();
	int first = -1, firstEnd = -1;
	for (int i = 0; i < n; i++)
	{
		if (lines[i].kind != IniLine::kSection || !IniEquals(lines[i].section, section)) continue;
		int end = i + 1;
		while (end < n && lines[end].kind != IniLine::kSection && lines[end].file == lines[i].file) end++;
		if (first < 0)
		{
			first = i;
			firstEnd = end;
		}
		for (int k = i + 1; k < end; k++)
			if (lines[k].kind == IniLine::kKey && IniEquals(lines[k].key, key))
			{
				size_t eq = lines[k].raw.find('=');
				lines[k].raw = lines[k].raw.substr(0, eq + 1) + value;
				lines[k].value = value;
				return;
			}
	}
	if (first < 0)
	{
		// a new section: at the end of file 0 (the skin)
		int pos = 0;
		while (pos < n && lines[pos].file == 0) pos++;
		std::vector<IniLine> add;
		IniLine blank;
		blank.section = section;
		if (pos > 0 && !lines[pos - 1].raw.empty()) add.push_back(blank);
		IniLine head;
		head.kind = IniLine::kSection;
		head.section = section;
		head.raw = "[" + section + "]";
		add.push_back(head);
		IniLine kv;
		kv.kind = IniLine::kKey;
		kv.section = section;
		kv.key = key;
		kv.value = value;
		kv.raw = key + "=" + value;
		add.push_back(kv);
		lines.insert(lines.begin() + pos, add.begin(), add.end());
		return;
	}
	int lastKey = first;
	for (int i = first + 1; i < firstEnd; i++)
		if (lines[i].kind == IniLine::kKey) lastKey = i;
	IniLine kv;
	kv.kind = IniLine::kKey;
	kv.section = lines[first].section;
	kv.key = key;
	kv.value = value;
	kv.raw = key + "=" + value;
	kv.file = lines[first].file;
	lines.insert(lines.begin() + lastKey + 1, kv);
}

std::string SkinFile::Serialize(int file) const
{
	bool cr = file < (int)crlfs.size() ? (bool)crlfs[file] : crlf;
	const char *eol = cr ? "\r\n" : "\n";
	std::string out;
	for (const IniLine &l : lines)
	{
		if (l.file != file) continue;
		out += l.raw;
		out += eol;
	}
	return out;
}

bool SkinFile::Save(std::string &error) const
{
	if (paths.empty())
	{
		// a file that was never loaded (a new one made in memory): written as file 0
		if (!WriteWholeFile(path, Serialize(0)))
		{
			error = "Cannot write " + path;
			return false;
		}
		return true;
	}
	bool ok = true;
	if (saved.size() != paths.size()) saved.resize(paths.size());
	for (int i = 0; i < (int)paths.size(); i++)
	{
		std::string text = Serialize(i);
		if (text == saved[i]) continue;
		if (!WriteWholeFile(paths[i], text))
		{
			error = "Cannot write " + paths[i];
			ok = false;
			continue;
		}
		saved[i] = text;
	}
	return ok;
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
