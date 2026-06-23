import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);

// This machine is Windows-on-ARM (win32/arm64); Remotion ships no bundled
// Chrome Headless Shell for that target, so use the system Chrome install.
Config.setBrowserExecutable("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe");
