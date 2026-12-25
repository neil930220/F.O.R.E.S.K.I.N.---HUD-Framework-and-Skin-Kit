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
	// as FindKey: the first section block that has the key, its last line there
	std::unordered_map<std::string, int> at;
	int block = 0, file = -1;
	for (const IniLine &l : f.lines)
	{
		if (l.kind == IniLine::kSection || l.file != file) block++;
		file = l.file;
		if (l.kind != IniLine::kKey) continue;
		std::string k = Key(l.section, l.key);
		auto r = at.emplace(k, block);
		if (r.second || r.first->second == block) kv[k] = l.value;
	}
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
	bool bom = data.size() >= 3 && (unsigned char)data[0] == 0xEF && (unsigned char)data[1] == 0xBB && (unsigned char)data[2] == 0xBF;
	if (bom) data.erase(0, 3);
	if ((int)boms.size() <= file) boms.resize(file + 1);
	boms[file] = bom;
	crlfOut = data.find("\r\n") != std::string::npos;

	std::string section;
	size_t pos = 0;
	while (pos <= data.size())
	{
		size_t end = data.find('\n', pos);
		if (end == std::string::npos) end = data.size();
		std::string raw = data.substr(pos, end - pos);
		IniLine line;
		line.eol = end == data.size() ? 3 : 1;
		if (line.eol == 1 && !raw.empty() && raw.back() == '\r')
		{
			raw.pop_back();
			line.eol = 2;
		}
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
	boms.clear();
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

// The line of a key: in the first block of that section that has it, and there the last one (the game takes the last
// when a key is in a section twice). file -1 = any. -1 = not there.
int SkinFile::FindKey(int file, const std::string &section, const std::string &key) const
{
	int n = (int)lines.size(), at = -1;
	for (int i = 0; i < n; i++)
	{
		const IniLine &l = lines[i];
		if (at >= 0 && (l.kind == IniLine::kSection || l.file != lines[at].file)) break;
		if ((file < 0 || l.file == file) && l.kind == IniLine::kKey && IniEquals(l.section, section) && IniEquals(l.key, key))
			at = i;
	}
	return at;
}

std::string SkinFile::Get(const std::string &section, const std::string &key) const
{
	int i = FindKey(-1, section, key);
	return i < 0 ? std::string() : lines[i].value;
}

std::string SkinFile::GetIn(int file, const std::string &section, const std::string &key) const
{
	int i = FindKey(file, section, key);
	return i < 0 ? std::string() : lines[i].value;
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

void SkinFile::Set(const std::string &section, const std::string &key, const std::string &value, int file)
{
	int n = (int)lines.size();
	int first = -1, firstEnd = -1;
	for (int i = 0; i < n; i++)
	{
		if (lines[i].kind != IniLine::kSection || !IniEquals(lines[i].section, section) || (file >= 0 && lines[i].file != file)) continue;
		int end = i + 1;
		while (end < n && lines[end].kind != IniLine::kSection && lines[end].file == lines[i].file) end++;
		if (first < 0)
		{
			first = i;
			firstEnd = end;
		}
		bool found = false;
		for (int k = i + 1; k < end; k++)
			if (lines[k].kind == IniLine::kKey && IniEquals(lines[k].key, key))
			{
				// (a key that is there twice: both, so it does not matter which one is read; the blanks after = stay)
				size_t at = lines[k].raw.find('=') + 1;
				while (at < lines[k].raw.size() && (lines[k].raw[at] == ' ' || lines[k].raw[at] == '\t')) at++;
				lines[k].raw = lines[k].raw.substr(0, at) + value;
				lines[k].value = value;
				found = true;
			}
		if (found) return;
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
	if (file < (int)boms.size() && boms[file]) out = "\xEF\xBB\xBF";
	bool open = false;	// the line before was the file's last one, without a line break: a line follows it now
	for (const IniLine &l : lines)
	{
		if (l.file != file) continue;
		if (open) out += eol;
		out += l.raw;
		open = l.eol == 3;
		if (l.eol == 1) out += "\n";
		else if (l.eol == 2) out += "\r\n";
		else if (!open) out += eol;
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
		std::string now;
		if (!saved[i].empty() && ReadWholeFile(paths[i], now) && now != saved[i])
		{
			size_t cut = paths[i].find_last_of("\\/");
			error = "NOT saved: " + (cut == std::string::npos ? paths[i] : paths[i].substr(cut + 1)) +
				" was changed outside the editor - press Re-read (this change is lost then)";
			ok = false;
			continue;
		}
		if (!WriteWholeFile(paths[i], text))
		{
			error = "Cannot write " + paths[i];
			saved[i].clear();	// what is on disk now is not known: the next Save writes the whole file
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
