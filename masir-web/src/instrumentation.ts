import { registerOTel } from "@vercel/otel";
import { unfit } from "./lib/production";

export function register() {
  const wrong = unfit(process.env);
  if (wrong.length) {
    const message = `Not fit for production, set: ${wrong.join(", ")}`;
    // Next only logs an error of this hook and then answers every request with 500, so the process ends here
    if (process.env.NEXT_RUNTIME === "nodejs") {
      console.error(message);
      process.exit(1);
    }
    throw new Error(message);
  }
  registerOTel({ serviceName: "masir-web" }); // exports OTLP to OTEL_EXPORTER_OTLP_ENDPOINT
}
