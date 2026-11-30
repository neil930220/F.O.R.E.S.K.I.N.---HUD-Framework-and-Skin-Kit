// HSF skin.ini model: keeps every line as it is, so the file can later be written back unchanged
// apart from the values that were edited.
#pragma once
#include <string>
#include <vector>

struct IniLine
{
	enum Kind { kOther, kSection, kKey };
	Kind		kind = kOther;
	std::string	raw;		// the line as read, without the line break
	std::string	section;	// section this line belongs to (for kSection: its own name)
	std::string	key;
	std::string	value;
};

struct WidgetInfo
{
	std::string	name;
	std::string	type;
	std::string	parent;
	bool		enabled = true;
	int			depth = 0;
	int			parentIndex = -1;
	std::vector<std::pair<std::string, std::string>> keys;
};

class SkinFile
{
public:
	bool Load(const std::string &path);
	std::string Get(const std::string &section, const std::string &key) const;
	void BuildWidgets(std::vector<WidgetInfo> &out) const;
	// Changes (or adds) one key; every other line stays exactly as it was.
	void Set(const std::string &section, const std::string &key, const std::string &value);
	std::string Serialize() const;
	bool Save(std::string &error) const;

	std::string				path;
	std::vector<IniLine>	lines;
	bool					crlf = false;
	bool					loaded = false;
};

bool IniEquals(const std::string &a, const std::string &b);
bool IsPlainNumber(const std::string &s);
bool ReadWholeFile(const std::string &path, std::string &out);
bool WriteWholeFile(const std::string &path, const std::string &data);
std::string ReadIniValue(const std::string &path, const std::string &section, const std::string &key);
