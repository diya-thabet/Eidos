// Runs the built application the way the container does.
import { cpSync } from "node:fs";

cpSync(".next/static", ".next/standalone/.next/static", { recursive: true });
cpSync("public", ".next/standalone/public", { recursive: true });
process.env.HOSTNAME = "127.0.0.1";
await import("../.next/standalone/server.js");
