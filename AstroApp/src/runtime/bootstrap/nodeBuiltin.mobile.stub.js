/**
 * Metro stub for Node built-ins on Android/iOS.
 * Desktop/Node paths remain real via require("node:*").
 */
function unavailable(name) {
  throw new Error(`[Aevara] Node builtin "${name}" is unavailable on mobile shells`);
}

const stub = new Proxy(
  {},
  {
    get(_target, prop) {
      if (prop === "__esModule") return true;
      if (prop === "default") return stub;
      return function () {
        return unavailable(String(prop));
      };
    },
  },
);

module.exports = stub;
