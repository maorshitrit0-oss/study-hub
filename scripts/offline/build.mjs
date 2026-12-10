import { build } from "esbuild";
const W = "/home/user/study-hub/web";
await build({
  entryPoints: ["render.tsx"], bundle: true, platform: "node", format: "cjs", outfile: "render.js", jsx: "automatic",
  nodePaths: [`${W}/node_modules`], logLevel: "warning",
  plugins: [{ name: "alias", setup(b) {
    b.onResolve({ filter: /CodeLines$/ }, () => ({ path: `${process.cwd()}/stub.tsx` }));
    b.onResolve({ filter: /^@\// }, async (a) => b.resolve(`${W}/src/${a.path.slice(2)}`, { kind: a.kind, resolveDir: W }));
  } }],
});
