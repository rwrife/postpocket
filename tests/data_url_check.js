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
const URL = { createObjectURL: blob => { downloaded = blob; return "blob:test"; }, revokeObjectURL() {} };
const context = vm.createContext({ document, Blob, URL, atob, Response, DecompressionStream, setTimeout() {} });
for (const script of scripts) vm.runInContext(script[1], context);
vm.runInContext("ready", context).then(async () => {
  if (button.disabled || !button.click || !status.textContent.startsWith("Ready to download")) {
    throw new Error(status.textContent);
  }
  button.click();
  process.stdout.write(Buffer.from(await downloaded.arrayBuffer()).toString("base64"));
}).catch(error => { console.error(error.message); process.exitCode = 1; });
