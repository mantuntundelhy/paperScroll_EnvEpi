// Optional: pre-fill the setup page of the APK with a server address (called by build-apk.* when one is given).
// The address is only a suggestion shown on first launch; the user can change it, and nothing else is built in.
import { readFileSync, writeFileSync } from "node:fs";
const server = (process.argv[2] || "").replace(/\/$/, "");
if (!/^https?:\/\/[^\s/]+$/.test(server)) { console.error("server must look like http://host:port"); process.exit(1); }
const page = new URL("../android/app/src/main/assets/public/index.html", import.meta.url);
writeFileSync(page, readFileSync(page, "utf8").replaceAll("__PAPERSCROLL_DEFAULT__", server));
console.log("setup page pre-filled with", server);
