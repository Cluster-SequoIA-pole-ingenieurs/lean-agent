import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "@sinclair/typebox";
import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";
import path from "node:path";

import { logExperimentEvent } from "./lib/experiment-log.ts";


const LAKE_BIN = process.env.LEAN_LAKE_BIN ?? "lake";
const KERN_BIN = process.env.KERN_BIN ?? "kern";


type CheckStatus =
  | "success"
  | "error"
  | "timeout"
  | "cancelled"
  | "infrastructure_error";

type CheckResult = {
  status: CheckStatus;
  exit_code: number | null;
  stdout: string;
  stderr: string;
};

function runProcess(
  command: string,
  args: string[],
  cwd: string,
  timeoutMs: number,
  signal: AbortSignal,
): Promise<CheckResult> {
  return new Promise((resolve) => {
    let settled = false;

    const finish = (result: CheckResult) => {
      if (settled) return;
      settled = true;
      resolve(result);
    };

    const child = execFile(
      command,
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

function runLean(
  file: string,
  leanRoot: string,
  timeoutMs: number,
  signal: AbortSignal,
): Promise<CheckResult> {
  return runProcess(
    LAKE_BIN,
    ["env", "lean", file],
    leanRoot,
    timeoutMs,
    signal,
  );
}

function runKern(
  filePath: string,
  leanRoot: string,
  timeoutMs: number,
  signal: AbortSignal,
): Promise<CheckResult> {
  /*
   * The Kern image already contains:
   *   - lean-toolchain
   *   - lakefile.toml
   *   - lake-manifest.json
   *   - .lake/packages
   *   - .lake/build
   *
   * Only the theorem file is mounted from the host.
   */

  const relativePath = path.relative(leanRoot, filePath);

  const kernTimeoutSeconds = Math.max(1, Math.ceil(timeoutMs / 1000));

  const kernArgs = [
    "box",
    "lean-check",
    "--image",
    "lean-agent:4.35.0-rc3",
    "--memory",
    "1g",
    "--net",
    "none",
    "--read-only",
    "--timeout",
    String(kernTimeoutSeconds),

    // Only expose the requested Lean file.
    "--volume",
    `${filePath}:/workspace/${relativePath}:ro`,

    "--workdir",
    "/workspace",

    "--",
    "lake",
    "env",
    "lean",
    relativePath,
  ];

  return runProcess(
    KERN_BIN,
    kernArgs,
    leanRoot,
    timeoutMs + 3000,
    signal,
  );
}

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "lean_check",

    label: "Lean Check",

    description:
      "Check a Lean 4 file using either the project's Lake environment directly or an isolated Kern sandbox.",

    parameters: Type.Object({
      file: Type.String({
        description:
          "Path to a Lean file inside the project's lean/ directory.",
      }),

      runner: Type.Optional(
        Type.Union([
          Type.Literal("direct"),
          Type.Literal("kern"),
        ]),
      ),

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
      const checkId = randomUUID();

      const projectRoot = process.cwd();
      const leanRoot = path.resolve(projectRoot, "lean");
      const filePath = path.resolve(projectRoot, params.file);

      // Only allow files inside the project's lean/ directory.
      const relativePath = path.relative(leanRoot, filePath);

      const timeoutMs = params.timeout_ms ?? 30000;
      const runner = params.runner ?? "direct";

      if (
        relativePath.startsWith("..") ||
        path.isAbsolute(relativePath) ||
        !relativePath.endsWith(".lean")
      ) {

        const durationMs = Date.now() - started;

        await logExperimentEvent(projectRoot, {
          event: "lean_check",
          check_id: checkId,
          timestamp: new Date().toISOString(),
          file: params.file,
          runner,
          timeout_ms: timeoutMs,
          status: "error",
          exit_code: -1,
          duration_ms: durationMs,
          stderr: "File must be a .lean file inside the project's lean/ directory.",
        });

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
            stderr:
              "File must be a .lean file inside the project's lean/ directory.",
            duration_ms: durationMs,
            runner,
          },
        };
      }

      try {
        const result =
          runner === "kern"
            ? await runKern(
                filePath,
                leanRoot,
                timeoutMs,
                _signal,
              )
            : await runLean(
                relativePath,
                leanRoot,
                timeoutMs,
                _signal,
              );

        const durationMs = Date.now() - started;

        await logExperimentEvent(projectRoot, {
          event: "lean_check",
          check_id: checkId,
          timestamp: new Date().toISOString(),
          file: params.file,
          runner,
          timeout_ms: timeoutMs,
          status: result.status,
          exit_code: result.exit_code,
          duration_ms: durationMs,
          stdout: result.stdout || undefined,
          stderr: result.stderr || undefined,
        });

        return {
          content: [
            {
              type: "text",
              text: [
                `Lean check: ${result.status}`,
                `Runner: ${runner}`,
                `File: ${params.file}`,
                `Exit code: ${result.exit_code ?? "none"}`,
                result.stdout ? `\nstdout:\n${result.stdout}` : "",
                result.stderr ? `\nstderr:\n${result.stderr}` : "",
              ].join("\n"),
            },
          ],
          details: {
            status: result.status,
            runner,
            exit_code: result.exit_code,
            stdout: result.stdout,
            stderr: result.stderr,
            duration_ms: durationMs,
          },
        };
      } catch (error: any) {
        const durationMs = Date.now() - started;

        await logExperimentEvent(projectRoot, {
          event: "lean_check",
          check_id: checkId,
          timestamp: new Date().toISOString(),
          file: params.file,
          runner,
          timeout_ms: timeoutMs,
          status: "infrastructure_error",
          exit_code: null,
          duration_ms: durationMs,
          stdout: error.stdout ?? undefined,
          stderr: error.stderr ?? error.message ?? undefined,
        });

        return {
          content: [
            {
              type: "text",
              text: [
                `Lean check failed for ${params.file}.`,
                `Runner: ${runner}`,
                error.stderr ? `\n${error.stderr}` : "",
                error.stdout ? `\n${error.stdout}` : "",
              ].join(""),
            },
          ],
          details: {
            status: "infrastructure_error",
            runner,
            exit_code: null,
            stdout: error.stdout ?? "",
            stderr: error.stderr ?? error.message ?? "",
            duration_ms: durationMs,
          },
        };
      }
    },
  });
}