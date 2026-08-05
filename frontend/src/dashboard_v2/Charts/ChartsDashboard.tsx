import { Suspense, lazy } from "react";
import { Box } from "@mui/material";

const EquityCurve = lazy(() => import("./EquityCurve"));
const LearningCurve = lazy(() => import("./LearningCurve"));
const DiscoveryFunnel = lazy(() => import("./DiscoveryFunnel"));
const PredictionFunnel = lazy(() => import("./PredictionFunnel"));

const ChartSkeleton = () => (
  <Box
    sx={{
      height: 320,
      borderRadius: 3,
      background: "#0B1220",
      border: "1px solid #1E293B",
    }}
  />
);

export default function ChartsDashboard() {
  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        gap: 2.5,
        mt: 2,
      }}
    >
      {/* ================= Row 1 ================= */}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: {
            xs: "1fr",
            lg: "1fr 1fr",
          },
          gap: 2.5,
        }}
      >
        <Suspense fallback={<ChartSkeleton />}>
          <EquityCurve />
        </Suspense>

        <Suspense fallback={<ChartSkeleton />}>
          <LearningCurve />
        </Suspense>
      </Box>

      {/* ================= Row 2 ================= */}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: {
            xs: "1fr",
            lg: "1fr 1fr",
          },
          gap: 2.5,
        }}
      >
        <Suspense fallback={<ChartSkeleton />}>
          <DiscoveryFunnel />
        </Suspense>

        <Suspense fallback={<ChartSkeleton />}>
          <PredictionFunnel />
        </Suspense>
      </Box>
    </Box>
  );
}