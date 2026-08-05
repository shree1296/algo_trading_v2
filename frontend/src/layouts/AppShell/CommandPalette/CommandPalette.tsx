import { useState, useEffect, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useShell } from "../context/ShellContext";
import { NAVIGATION_MODULES } from "../Navigation/modules";
import { Search, ArrowRight } from "lucide-react";

interface CommandItem {
  id: string;
  label: string;
  path?: string;
  action?: () => void;
  group: string;
}

export function CommandPalette() {
  const { commandPaletteOpen, setCommandPaletteOpen, toggleDeveloperConsole, toggleCommandPalette } = useShell();
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  // Build command list
  const commands: CommandItem[] = [
    ...NAVIGATION_MODULES.map((m) => ({
      id: `nav-${m.id}`,
      label: `Go to ${m.label}`,
      path: m.path,
      group: "Navigation",
    })),
    {
      id: "dev-console",
      label: "Toggle Developer Console",
      action: toggleDeveloperConsole,
      group: "System",
    },
    {
      id: "close-palette",
      label: "Close Command Palette",
      action: () => toggleCommandPalette(),
      group: "System",
    },
  ];

  // Filter based on query
  const filtered = query.trim()
    ? commands.filter((c) => c.label.toLowerCase().includes(query.toLowerCase()))
    : commands;

  // Focus input on open
  useEffect(() => {
    if (commandPaletteOpen && inputRef.current) {
      inputRef.current.focus();
      setQuery("");
      setSelectedIndex(0);
    }
  }, [commandPaletteOpen]);

  const execute = useCallback(
    (item: CommandItem) => {
      if (item.path) {
        navigate(item.path);
      } else if (item.action) {
        item.action();
      }
      setCommandPaletteOpen(false);
    },
    [navigate, setCommandPaletteOpen],
  );

  // Keyboard handling
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setSelectedIndex((i) => Math.min(i + 1, filtered.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSelectedIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && filtered[selectedIndex]) {
      e.preventDefault();
      execute(filtered[selectedIndex]);
    } else if (e.key === "Escape") {
      setCommandPaletteOpen(false);
    }
  };

  if (!commandPaletteOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(0,0,0,0.6)",
          zIndex: 1100,
        }}
        onClick={() => setCommandPaletteOpen(false)}
      />

      {/* Palette */}
      <div
        style={{
          position: "fixed",
          top: "15%",
          left: "50%",
          transform: "translateX(-50%)",
          width: 480,
          maxHeight: 400,
          background: "#0B1220",
          border: "1px solid #1E293B",
          borderRadius: 12,
          zIndex: 1101,
          display: "flex",
          flexDirection: "column",
          boxShadow: "0 20px 60px rgba(0,0,0,0.5)",
          overflow: "hidden",
        }}
      >
        {/* Search Input */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
            padding: "10px 14px",
            borderBottom: "1px solid #1E293B",
          }}
        >
          <Search size={14} style={{ color: "#64748B", flexShrink: 0 }} />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
            onKeyDown={handleKeyDown}
            placeholder="Search pages, commands..."
            style={{
              flex: 1,
              background: "none",
              border: "none",
              outline: "none",
              color: "#F8FAFC",
              fontSize: 13,
              fontWeight: 600,
            }}
          />
        </div>

        {/* Results */}
        <div style={{ flex: 1, overflow: "auto", padding: "4px 0" }}>
          {filtered.length === 0 && (
            <div style={{ padding: 20, textAlign: "center", color: "#64748B", fontSize: 11 }}>
              No results found
            </div>
          )}
          {filtered.map((item, idx) => (
            <div
              key={item.id}
              onClick={() => execute(item)}
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "8px 14px",
                cursor: "pointer",
                background: idx === selectedIndex ? "rgba(59, 130, 246, 0.1)" : "transparent",
                borderLeft: idx === selectedIndex ? "2px solid #3B82F6" : "2px solid transparent",
                fontSize: 12,
              }}
              onMouseEnter={() => setSelectedIndex(idx)}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontWeight: 700, color: "#F8FAFC" }}>{item.label}</span>
                <span
                  style={{
                    fontSize: 8,
                    fontWeight: 700,
                    textTransform: "uppercase",
                    color: "#475569",
                    background: "#1E293B",
                    padding: "1px 5px",
                    borderRadius: 3,
                  }}
                >
                  {item.group}
                </span>
              </div>
              {item.path && <ArrowRight size={12} style={{ color: "#64748B" }} />}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

