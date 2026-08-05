import React from "react";
import {
  Box,
  Card,
  CardContent,
  Typography,
} from "@mui/material";

import ChevronRightIcon from "@mui/icons-material/ChevronRight";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";

const STAGES = [
  "Captured",
  "Resolved",
  "Validated",
  "Learned",
  "Model Version",
];

export default function PredictionPipeline() {
  return (
    <Card
      elevation={0}
      sx={{
        borderRadius: 3,
        background: "#0B1220",
        border: "1px solid #1E293B",
      }}
    >
      <CardContent sx={{ p: 2.5 }}>
        {/* Header */}
        <Typography
          sx={{
            color: "#CBD5E1",
            fontWeight: 800,
            fontSize: 14,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            mb: 2,
          }}
        >
          AI Prediction Pipeline
        </Typography>

        {/* Horizontal Pipeline */}
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            overflowX: "auto",
            py: 1,
          }}
        >
          {STAGES.map((stage, index) => (
            <React.Fragment key={stage}>
              {/* Stage */}
              <Box
                sx={{
                  width: 160,
                  minWidth: 160,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <CheckCircleIcon
                  sx={{
                    color: "#3B82F6",
                    fontSize: 28,
                    mb: 1,
                  }}
                />

                <Typography
                  align="center"
                  sx={{
                    color: "#F8FAFC",
                    fontWeight: 700,
                    fontSize: 13,
                  }}
                >
                  {stage}
                </Typography>
              </Box>

              {/* Arrow */}
              {index < STAGES.length - 1 && (
                <ChevronRightIcon
                  sx={{
                    color: "#475569",
                    fontSize: 32,
                    mx: 1,
                    flexShrink: 0,
                  }}
                />
              )}
            </React.Fragment>
          ))}
        </Box>
      </CardContent>
    </Card>
  );
}