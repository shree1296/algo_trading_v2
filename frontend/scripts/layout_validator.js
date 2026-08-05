import fs from "node:fs";
import path from "node:path";

const COMPONENTS = [
  "src/App.tsx",
  "src/components/Sidebar.tsx",
  "src/components/Dashboard.tsx",
  "src/components/KPICards.tsx",
  "src/components/OrdersTable.tsx",
  "src/components/LiveScanner.tsx",
  "src/components/NiftyCard.tsx",
  "src/components/BankNiftyCard.tsx"
];

console.log("\n==============================");
console.log(" FRONTEND LAYOUT VALIDATOR");
console.log("==============================\n");

function checkFile(file) {
  const full = path.join(process.cwd(), file);

  if (!fs.existsSync(full)) {
    console.log(`[FAIL] Missing ${file}`);
    return;
  }

  const content = fs.readFileSync(full, "utf8");

  console.log(`\nChecking: ${file}`);

  // App Layout
  if (file.includes("App.tsx")) {
    if (!content.includes("flex flex-row")) {
      console.log("[FAIL] App missing flex-row layout");
    } else {
      console.log("[PASS] App uses flex-row");
    }

    if (!content.includes("<Sidebar")) {
      console.log("[FAIL] Sidebar not mounted");
    } else {
      console.log("[PASS] Sidebar mounted");
    }

    if (!content.includes("flex-1")) {
      console.log("[FAIL] Main content missing flex-1");
    } else {
      console.log("[PASS] Main content flex-1");
    }
  }

  // Sidebar
  if (file.includes("Sidebar.tsx")) {
    const widthMatch = content.match(/w-\[(.*?)\]/);

    if (widthMatch) {
      console.log(`[PASS] Sidebar width ${widthMatch[1]}`);
    } else {
      console.log("[WARN] Sidebar fixed width not found");
    }

    if (!content.includes("h-screen")) {
      console.log("[FAIL] Sidebar missing h-screen");
    } else {
      console.log("[PASS] Sidebar full height");
    }

    if (!content.includes("flex-shrink-0")) {
      console.log("[FAIL] Sidebar may collapse");
    } else {
      console.log("[PASS] Sidebar protected from shrinking");
    }
  }

  // Dashboard
  if (file.includes("Dashboard.tsx")) {
    if (content.includes("items-center")) {
      console.log(
        "[CRITICAL] Dashboard contains items-center -> causes center alignment"
      );
    }

    if (content.includes("justify-center")) {
      console.log(
        "[CRITICAL] Dashboard contains justify-center -> causes vertical centering"
      );
    }

    if (content.includes("max-w-sm")) {
      console.log(
        "[CRITICAL] Dashboard width restricted by max-w-sm"
      );
    }

    if (content.includes("w-fit")) {
      console.log(
        "[CRITICAL] Dashboard width restricted by w-fit"
      );
    }

    if (content.includes("p-8")) {
      console.log("[PASS] Dashboard padding exists");
    }
  }

  // KPI Cards
  if (file.includes("KPICards.tsx")) {
    if (content.includes("grid-cols-6")) {
      console.log("[PASS] KPI grid 6 columns");
    } else {
      console.log("[WARN] KPI grid not fixed 6 columns");
    }
  }
}

COMPONENTS.forEach(checkFile);

console.log("\n==============================");
console.log(" VALIDATION COMPLETE");
console.log("==============================\n");