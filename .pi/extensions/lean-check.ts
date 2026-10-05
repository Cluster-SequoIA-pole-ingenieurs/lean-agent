import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "@sinclair/typebox";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import path from "node:path";

const execFileAsync = promisify(execFile);

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "lean_check",

    label: "Lean Check",

    description:
      "Check a Lean 4 file using the project's Lake environment.",

    parameters: Type.Object({
      file: Type.String({
        description: "Path to a Lean file inside the project's lean/ directory.",
      }),
    }),

    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      const started = Date.now();

      const projectRoot = process.cwd();
      const leanRoot = path.resolve(projectRoot, "lean");
      const filePath = path.resolve(projectRoot, params.file);

      // Only allow files inside the project's lean/ directory.
      const relativePath = path.relative(leanRoot, filePath);

      if (
        relativePath.startsWith("..") ||
        path.isAbsolute(relativePath) ||
        !relativePath.endsWith(".lean")
      ) {
        return {
          content: [
            {
              type: "text",
              text: `Rejected file path: ${params.file}`,
            },
          ],
          details: {
            status: "error",
            exit_code: -1,
            stdout: "",
            stderr: "File must be a .lean file inside the project's lean/ directory.",
            duration_ms: Date.now() - started,
          },
        };
      }

      try {
        const result = await execFileAsync(
          "lake",
          ["env", "lean", relativePath],
          {
            cwd: leanRoot,
            maxBuffer: 1024 * 1024,
          },
        );

        return {
          content: [
            {
              type: "text",
              text: [
                `Lean accepted ${params.file}.`,
                result.stdout ? `\n${result.stdout}` : "",
                result.stderr ? `\n${result.stderr}` : "",
              ].join(""),
            },
          ],
          details: {
            status: "success",
            exit_code: 0,
            stdout: result.stdout,
            stderr: result.stderr,
            duration_ms: Date.now() - started,
          },
        };
      } catch (error: any) {
        return {
          content: [
            {
              type: "text",
              text: [
                `Lean rejected ${params.file}.`,
                error.stderr ? `\n${error.stderr}` : "",
                error.stdout ? `\n${error.stdout}` : "",
              ].join(""),
            },
          ],
          details: {
            status: "error",
            exit_code: error.code ?? 1,
            stdout: error.stdout ?? "",
            stderr: error.stderr ?? "",
            duration_ms: Date.now() - started,
          },
        };
      }
    },
  });
}