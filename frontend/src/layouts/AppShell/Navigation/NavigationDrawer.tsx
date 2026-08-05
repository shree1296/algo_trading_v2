import { useEffect, useRef } from "react";
import { useLocation } from "react-router-dom";
import { useShell } from "../context/ShellContext";
import { NavigationSidebar } from "./NavigationSidebar";
import styles from "./NavigationDrawer.module.css";

/**
 * NavigationDrawer — floating left drawer that hosts the reused
 * NavigationSidebar component. Replaces the permanent sidebar.
 *
 * Behavior:
 *  - ☰ (GlobalHeader toggleSidebar) opens/closes via ShellContext
 *  - Esc closes
 *  - Clicking backdrop (outside) closes
 *  - Selecting a navigation item closes
 *  - Focus trap + keyboard navigation while open
 *
 * Performance:
 *  - Mounted once, always in the DOM (hidden via translateX)
 *  - GPU-only animation: transform + opacity, will-change
 *  - Reuses the existing NavigationSidebar — single navigation source
 */
export function NavigationDrawer() {
  const { navigationDrawerOpen, setNavigationDrawerOpen } = useShell();
  const drawerRef = useRef<HTMLDivElement>(null);
  const location = useLocation();
  const prevPathRef = useRef(location.pathname);

  // Close drawer on actual route change (selecting a navigation item).
  useEffect(() => {
    if (prevPathRef.current !== location.pathname) {
      prevPathRef.current = location.pathname;
      setNavigationDrawerOpen(false);
    }
  }, [location.pathname, setNavigationDrawerOpen]);

  // Focus trap, initial focus, and keyboard navigation while open.
  useEffect(() => {
    if (!navigationDrawerOpen) return;

    const drawer = drawerRef.current;
    if (!drawer) return;

    const getFocusable = () =>
      Array.from(
        drawer.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );

    const focusable = getFocusable();
    if (focusable.length > 0) focusable[0].focus();
    document.body.style.overflow = "hidden";

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        setNavigationDrawerOpen(false);
        return;
      }

      const links = getFocusable();
      if (links.length === 0) return;
      const first = links[0];
      const last = links[links.length - 1];
      const activeIdx = links.indexOf(document.activeElement as HTMLElement);

      if (e.key === "Tab") {
        if (e.shiftKey && (activeIdx === 0 || document.activeElement === drawer)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && activeIdx === links.length - 1) {
          e.preventDefault();
          first.focus();
        }
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        links[Math.min(activeIdx + 1, links.length - 1)].focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        links[Math.max(activeIdx - 1, 0)].focus();
      } else if (e.key === "Home") {
        e.preventDefault();
        first.focus();
      } else if (e.key === "End") {
        e.preventDefault();
        last.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = "";
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [navigationDrawerOpen, setNavigationDrawerOpen]);

  // Close when any navigation link inside the drawer is activated
  // (covers the case where the target route is already active).
  const handleDrawerClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest("a")) {
      setNavigationDrawerOpen(false);
    }
  };

  return (
    <>
      {/* Backdrop — blurred scrim, closes on outside click */}
      <div
        className={`${styles.backdrop} ${navigationDrawerOpen ? styles.backdropVisible : ""}`}
        onClick={() => setNavigationDrawerOpen(false)}
        aria-hidden="true"
      />

      {/* Drawer panel — always mounted, slides in/out via transform */}
      <div
        ref={drawerRef}
        role="dialog"
        aria-label="Navigation menu"
        aria-modal="true"
        aria-hidden={!navigationDrawerOpen}
        onClick={handleDrawerClick}
        className={`${styles.drawer} ${navigationDrawerOpen ? styles.drawerOpen : styles.drawerClosed}`}
      >
        <NavigationSidebar collapsed={false} />
      </div>
    </>
  );
}

