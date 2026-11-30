const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
const status = { textContent: "" };
const button = { disabled: true, addEventListener: (_, fn) => { button.click = fn; } };
let downloaded;
const document = {
  getElementById: id => id === "status" ? status : button,
  createElement: () => ({ click() {} })
};
class Blob { constructor(parts) { downloaded = Buffer.from(parts[0]); } }
const URL = { createObjectURL: () => "blob:test", revokeObjectURL() {} };
const context = vm.createContext({ document, Blob, URL, atob, setTimeout() {} });
for (const script of scripts) vm.runInContext(script[1], context);
if (button.disabled || !button.click || !status.textContent.startsWith("Ready to download")) {
  throw new Error(status.textContent);
}
button.click();
process.stdout.write(downloaded.toString("base64"));
