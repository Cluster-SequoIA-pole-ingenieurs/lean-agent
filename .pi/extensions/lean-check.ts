import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "@sinclair/typebox";
import { execFile } from "node:child_process";
import path from "node:path";


function runLean(
  args: string[],
  cwd: string,
  timeoutMs: number,
  signal: AbortSignal,
): Promise<{
  status: "success" | "error" | "timeout" | "cancelled" | "infrastructure_error";
  exit_code: number | null;
  stdout: string;
  stderr: string;
}> {
  return new Promise((resolve) => {
    let settled = false;

    const finish = (
      result: {
        status: "success" | "error" | "timeout" | "cancelled" | "infrastructure_error";
        exit_code: number | null;
        stdout: string;
        stderr: string;
      },
    ) => {
      if (settled) return;
      settled = true;
      resolve(result);
    };

    const child = execFile(
    "lake",
    args,
    {
        cwd,
        timeout: timeoutMs,
        maxBuffer: 1024 * 1024,
    },
    (error, stdout, stderr) => {
        if (!error) {
        finish({
            status: "success",
            exit_code: 0,
            stdout,
            stderr,
        });
        return;
        }

        const err = error as NodeJS.ErrnoException & {
        killed?: boolean;
        signal?: NodeJS.Signals;
        };

        if (err.code === "ETIMEDOUT" || err.killed) {
        finish({
            status: "timeout",
            exit_code: null,
            stdout,
            stderr,
        });
        return;
        }

        if (typeof err.code === "number") {
        finish({
            status: "error",
            exit_code: err.code,
            stdout,
            stderr,
        });
        return;
        }

        finish({
        status: "infrastructure_error",
        exit_code: null,
        stdout,
        stderr: err.message,
        });
    },
    );

    signal.addEventListener(
    "abort",
    () => {
        child.kill("SIGTERM");

        finish({
        status: "cancelled",
        exit_code: null,
        stdout: "",
        stderr: "Lean check cancelled.",
        });
    },
    { once: true },
    );
  });
}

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
      timeout_ms: Type.Optional(
        Type.Number({
        description: "Maximum execution time in milliseconds.",
        minimum: 100,
        maximum: 120000,
        }),
    ),
    }),

    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      const started = Date.now();

      const projectRoot = process.cwd();
      const leanRoot = path.resolve(projectRoot, "lean");
      const filePath = path.resolve(projectRoot, params.file);

      // Only allow files inside the project's lean/ directory.
      const relativePath = path.relative(leanRoot, filePath);

      const timeoutMs = params.timeout_ms ?? 30000;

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
        const result = await runLean(
            ["env", "lean", relativePath],
            leanRoot,
            timeoutMs,
            _signal,
        );

        return {
        content: [
            {
            type: "text",
            text: [
                `Lean check: ${result.status}`,
                `File: ${params.file}`,
                `Exit code: ${result.exit_code ?? "none"}`,
                result.stdout ? `\nstdout:\n${result.stdout}` : "",
                result.stderr ? `\nstderr:\n${result.stderr}` : "",
            ].join("\n"),
            },
        ],

        details: {
            status: result.status,
            exit_code: result.exit_code,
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