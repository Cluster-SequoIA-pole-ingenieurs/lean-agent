import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";

export type ExperimentEvent =
  | {
      event: "run_start";
      run_id: string;
      timestamp: string;
      theorem_file: string;
      theorem_name: string;
      source_file?: string;
      file_prepared: boolean;
      benchmark_level?: number;
      runner?: "direct" | "kern";
    }
  | {
      event: "lean_check";
      run_id: string | null;
      check_id: string;
      timestamp: string;

      file: string;
      runner: "direct" | "kern";
      timeout_ms: number;

      status:
        | "success"
        | "error"
        | "timeout"
        | "cancelled"
        | "infrastructure_error";

      exit_code: number | null;
      duration_ms: number;

      stdout?: string;
      stderr?: string;
    }
  | {
      event: "run_finish";
      run_id: string;
      timestamp: string;
      status: "success" | "failure" | "aborted";
    };

export async function logExperimentEvent(
  projectRoot: string,
  event: ExperimentEvent,
): Promise<void> {
  const logDir = path.join(projectRoot, "experiments");
  const logFile = path.join(logDir, "events.jsonl");

  await mkdir(logDir, { recursive: true });

  await appendFile(
    logFile,
    `${JSON.stringify(event)}\n`,
    "utf8",
  );
}