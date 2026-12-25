// Minimal copies of the xNVSE 6.4.9 plugin interface (PluginAPI.h) - only what HSFEditor uses.
#pragma once
#include <cstdint>

typedef uint32_t PluginHandle;

struct PluginInfo
{
	uint32_t	infoVersion;	// 1
	const char	*name;
	uint32_t	version;
};

struct NVSEInterface
{
	uint32_t	nvseVersion;
	uint32_t	runtimeVersion;
	uint32_t	editorVersion;
	uint32_t	isEditor;
	void		*RegisterCommand;
	void		*SetOpcodeBase;
	void *		(*QueryInterface)(uint32_t id);
	PluginHandle (*GetPluginHandle)(void);
	void		*RegisterTypedCommand;
	const char *(*GetRuntimeDirectory)();
};

enum
{
	kInterface_Messaging = 2,
	kInterface_CommandTable = 3,
	kInterface_Script = 6,
	kInterface_EventManager = 8,
};

struct NVSECommandTableInterface
{
	uint32_t	version;
	void		*Start;
	void		*End;
	void		*GetByOpcode;
	const void *(*GetByName)(const char *name);		// the rest is not used here
};

struct NVSEMessage
{
	const char	*sender;
	uint32_t	type;
	uint32_t	dataLen;
	void		*data;
};

typedef void (*NVSEEventCallback)(NVSEMessage *msg);

struct NVSEMessagingInterface
{
	uint32_t	version;
	bool		(*RegisterListener)(PluginHandle listener, const char *sender, NVSEEventCallback handler);
	bool		(*Dispatch)(PluginHandle sender, uint32_t messageType, void *data, uint32_t dataLen, const char *receiver);
};

enum
{
	kMessage_PostLoad = 0,			// every plugin is loaded
	kMessage_ExitToMainMenu = 2,
	kMessage_PreLoadGame = 6,		// before the game reads the save
	kMessage_NewGame = 14,
	kMessage_DeferredInit = 18,
	kMessage_MainGameLoop = 20,
	kMessage_OnFramePresent = 24,
};

// NVSEArrayVarInterface::Element - a union of 8 bytes followed by the type byte.
struct NVSEElement
{
	union
	{
		char	*str;
		void	*arr;
		void	*form;
		double	num;
	};
	uint8_t		type;		// 1 = number, 2 = form, 3 = string, 4 = array
	uint8_t		pad[7];
};

struct NVSEScriptInterface
{
	bool		(*CallFunction)(void *funcScript, void *callingObj, void *container, NVSEElement *result, uint8_t numArgs, ...);
	uint32_t	(*GetFunctionParams)(void *funcScript, uint8_t *paramTypesOut);
	void		*ExtractArgsEx;
	void		*ExtractFormatStringArgs;
	bool		(*CallFunctionAlt)(void *funcScript, void *callingObj, uint8_t numArgs, ...);
	void *		(*CompileScript)(const char *scriptText);
	void *		(*CompileExpression)(const char *expression);
};

// xNVSE 6.x NVSEEventManagerInterface - the first four members only (PluginAPI.h, struct NVSEEventManagerInterface)
struct NVSEEventManagerInterface
{
	typedef void (*NativeEventHandler)(void *thisObj, void *parameters);
	bool	(*RegisterEvent)(const char *name, uint8_t numParams, uint8_t *paramTypes, uint32_t flags);
	void	*DispatchEvent;
	void	*DispatchEventAlt;
	bool	(*SetNativeEventHandler)(const char *eventName, NativeEventHandler func);
};
enum { kEventFlag_AllowScriptDispatch = 1 << 2 };
