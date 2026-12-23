// HSF skin.ini model: keeps every line as it is, so the file can later be written back unchanged
// apart from the values that were edited.
// The model can hold more than one file: the skin.ini (file 0) and the addon.ini of every addon that is loaded
// (AddFile, file 1..). All lines sit in one list, each tagged with its file, so reading a key, the widget list, undo
// and the editor's panels work on skin and addons alike; Save writes every file whose text changed.
#pragma once
#include <string>
#include <vector>
#include <unordered_map>

struct IniLine
{
	enum Kind { kOther, kSection, kKey };
	Kind		kind = kOther;
	std::string	raw;		// the line as read, without the line break
	std::string	section;	// section this line belongs to (for kSection: its own name)
	std::string	key;
	std::string	value;
	int			file = 0;	// 0 = the skin.ini, 1.. = the addon.ini files added with AddFile
	char		eol = 0;	// its line break: 1 = LF, 2 = CRLF, 3 = none (the last line), 0 = as most of the file (a new line)

	bool operator==(const IniLine &o) const { return file == o.file && eol == o.eol && raw == o.raw && section == o.section; }
};

struct WidgetInfo
{
	std::string	name;
	std::string	type;
	std::string	parent;
	bool		enabled = true;
	int			depth = 0;
	int			parentIndex = -1;
	int			file = 0;	// the file its section is in (0 = the skin, 1.. = an addon)
	std::vector<std::pair<std::string, std::string>> keys;
};

class SkinFile
{
public:
	bool Load(const std::string &path);
	// Another ini behind the ones already held (an addon.ini). False when it cannot be read.
	bool AddFile(const std::string &path);
	// (A key that is in the section twice: the last line, as the game reads it.)
	std::string Get(const std::string &section, const std::string &key) const;
	// The key in one file only (Get takes the first section of that name in any file).
	std::string GetIn(int file, const std::string &section, const std::string &key) const;
	// The file of the first section of that name (0 when there is none).
	int FileOf(const std::string &section) const;
	void BuildWidgets(std::vector<WidgetInfo> &out) const;
	// Changes (or adds) one key; every other line stays exactly as it was. A section that is in more than one file
	// (Palette): the one that has the key, else the first. A new section goes to the end of file 0.
	void Set(const std::string &section, const std::string &key, const std::string &value, int file = -1);	// file: only there (-1 = where the key is)
	std::string Serialize(int file = 0) const;
	// Writes every file whose text differs from what was read or last written. A file that something else changed on
	// disk since then is not written (error says so).
	bool Save(std::string &error) const;

	std::string				path;		// file 0
	std::vector<std::string> paths;		// every file, [0] = path
	std::vector<bool>		crlfs;
	mutable std::vector<std::string> saved;	// each file's text as last read or written; empty = write it at the next Save
	std::vector<bool>		boms;		// a file that starts with the UTF-8 mark keeps it
	std::vector<IniLine>	lines;
	bool					crlf = false;	// file 0
	bool					loaded = false;

private:
	bool ReadInto(const std::string &path, int file, bool &crlfOut);
	int FindKey(int file, const std::string &section, const std::string &key) const;
};

// A hashed copy of every key of a SkinFile (lower-case "section\x1fkey" -> value of the line that Get
// finds), for code that looks many keys up at once (ComputeRestart, the F11 diff). Build it again after a change.
struct IniIndex
{
	std::unordered_map<std::string, std::string> kv;
	void Build(const SkinFile &f);
	std::string Get(const std::string &section, const std::string &key) const;
	static std::string Key(const std::string &section, const std::string &key);
};

bool IniEquals(const std::string &a, const std::string &b);
bool IsPlainNumber(const std::string &s);
bool ReadWholeFile(const std::string &path, std::string &out);
bool WriteWholeFile(const std::string &path, const std::string &data);
std::string ReadIniValue(const std::string &path, const std::string &section, const std::string &key);
