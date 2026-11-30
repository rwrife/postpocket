const fs = require("node:fs");
const vm = require("node:vm");
const { webcrypto } = require("node:crypto");

const [htmlPath, postsPath, manifestPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
const context = vm.createContext({ crypto: webcrypto, atob, setTimeout, TextEncoder });
for (const script of scripts) vm.runInContext(script[1], context);
context.decodePosts(fs.readFileSync(postsPath, "utf8"), fs.readFileSync(manifestPath, "utf8"),
                    process.env.POSTPOCKET_TEST_PASSWORD || "")
  .then(result => process.stdout.write(process.argv[5] === "--name" ? result.name : Buffer.from(result.data).toString("base64")))
  .catch(error => { console.error(error.message); process.exitCode = 1; });
