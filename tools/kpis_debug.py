import os
import sys
import json
import time
import requests
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

class FrontendDiagnoser:
    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.issues = []
        self.fixes = []
        self.start_time = datetime.now()
        self.config = self._load_config()

    def _load_config(self) -> Dict:
        """Load default configuration"""
        return {
            "backend_url": "http://127.0.0.1:8000",
            "frontend_dir": self.project_root / "frontend",
            "expected_frontend_files": [
                "dist/index.html",
                "dist/assets/main.js",
                "dist/assets/main.css",
                "src/config.js",
                "src/App.vue",
                "src/main.js"
            ],
            "required_api_endpoints": [
                "/health",
                "/api/v1/kpi",
                "/api/v1/kpi/summary",
                "/api/v1/market/regime",
                "/api/v1/signals/live",
                "/market-stream"
            ],
            "common_kpi_selectors": [
                ".kpi-container",
                "#kpi-dashboard",
                "[data-kpi]",
                ".performance-metrics",
                ".signal-stats"
            ]
        }

    def _log_issue(self, issue: str, severity: str = "high", details: Optional[Dict] = None):
        """Log an issue with timestamp and severity"""
        self.issues.append({
            "timestamp": datetime.now().isoformat(),
            "issue": issue,
            "severity": severity,
            "details": details or {}
        })
        print(f"[ISSUE {severity.upper()}] {issue}")

    def _log_fix(self, fix: str, success: bool = True, details: Optional[Dict] = None):
        """Log a fix attempt"""
        self.fixes.append({
            "timestamp": datetime.now().isoformat(),
            "fix": fix,
            "success": success,
            "details": details or {}
        })
        status = "SUCCESS" if success else "FAILED"
        print(f"[FIX {status}] {fix}")

    def check_backend_connectivity(self) -> bool:
        """Check if backend is running and accessible"""
        print("\n" + "="*80)
        print("BACKEND CONNECTIVITY CHECK")
        print("="*80)

        try:
            response = requests.get(f"{self.config['backend_url']}/health", timeout=5)
            if response.status_code == 200:
                print("✅ Backend is running and healthy")
                return True
            else:
                self._log_issue(
                    f"Backend returned status {response.status_code}",
                    "critical",
                    {"status_code": response.status_code}
                )
                return False
        except requests.exceptions.RequestException as e:
            self._log_issue(
                "Backend not accessible",
                "critical",
                {"error": str(e), "url": f"{self.config['backend_url']}/health"}
            )
            return False

    def start_backend(self) -> bool:
        """Attempt to start the backend if not running"""
        print("\n🚀 Attempting to start backend...")
        try:
            # Kill any existing processes
            self._kill_existing_processes()

            # Start backend using launch.py
            process = subprocess.Popen(
                [sys.executable, "launch.py"],
                cwd=self.project_root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                env={**os.environ, "PYTHONPATH": str(self.project_root)}
            )

            # Wait for backend to start
            for _ in range(30):  # Wait up to 30 seconds
                time.sleep(1)
                try:
                    response = requests.get(f"{self.config['backend_url']}/health", timeout=2)
                    if response.status_code == 200:
                        self._log_fix("Backend started successfully")
                        return True
                except:
                    continue

            self._log_fix("Backend failed to start within 30 seconds", False)
            return False
        except Exception as e:
            self._log_fix(f"Failed to start backend: {e}", False)
            return False

    def _kill_existing_processes(self):
        """Kill any existing Python/Uvicorn processes"""
        try:
            if sys.platform == "win32":
                subprocess.run("taskkill /f /im uvicorn.exe", shell=True, check=False)
                subprocess.run("taskkill /f /im python.exe", shell=True, check=False)
            else:
                subprocess.run("pkill -f uvicorn", shell=True, check=False)
                subprocess.run("pkill -f 'python.*launch.py'", shell=True, check=False)
            time.sleep(2)
            self._log_fix("Killed existing server processes")
        except Exception as e:
            self._log_fix(f"Could not kill existing processes: {e}", False)

    def check_required_api_endpoints(self) -> bool:
        """Check if all required API endpoints are working"""
        print("\n" + "="*80)
        print("API ENDPOINTS CHECK")
        print("="*80)

        all_good = True
        for endpoint in self.config["required_api_endpoints"]:
            url = f"{self.config['backend_url']}{endpoint}"
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    print(f"✅ {endpoint}")
                else:
                    print(f"❌ {endpoint} (Status: {response.status_code})")
                    self._log_issue(
                        f"Endpoint {endpoint} returned status {response.status_code}",
                        "high",
                        {"endpoint": endpoint, "status": response.status_code}
                    )
                    all_good = False
            except Exception as e:
                print(f"❌ {endpoint} (Error: {str(e)[:50]})")
                self._log_issue(
                    f"Endpoint {endpoint} not accessible",
                    "high",
                    {"endpoint": endpoint, "error": str(e)}
                )
                all_good = False

        return all_good

    def check_frontend_files(self) -> bool:
        """Check if frontend files exist and are properly built"""
        print("\n" + "="*80)
        print("FRONTEND FILES CHECK")
        print("="*80)

        frontend_dir = self.config["frontend_dir"]
        if not frontend_dir.exists():
            self._log_issue(
                f"Frontend directory not found: {frontend_dir}",
                "critical"
            )
            return False

        all_good = True
        for file_path in self.config["expected_frontend_files"]:
            full_path = frontend_dir / file_path
            if full_path.exists():
                size = full_path.stat().st_size
                print(f"✅ {file_path:40} ({size:,} bytes)")
            else:
                print(f"❌ Missing: {file_path}")
                self._log_issue(
                    f"Frontend file missing: {file_path}",
                    "high"
                )
                all_good = False

        return all_good

    def build_frontend(self) -> bool:
        """Attempt to build the frontend"""
        print("\n🛠️ Attempting to build frontend...")
        try:
            frontend_dir = self.config["frontend_dir"]
            if not (frontend_dir / "package.json").exists():
                self._log_fix("No package.json found - not a Node.js project", False)
                return False

            # Check if npm is available
            try:
                subprocess.run(["npm", "--version"], check=True, capture_output=True)
            except:
                self._log_fix("npm not found - Node.js not installed", False)
                return False

            # Run npm install and build
            subprocess.run(["npm", "install"], cwd=frontend_dir, check=True)
            subprocess.run(["npm", "run", "build"], cwd=frontend_dir, check=True)

            self._log_fix("Frontend built successfully")
            return True
        except Exception as e:
            self._log_fix(f"Frontend build failed: {e}", False)
            return False

    def check_frontend_config(self) -> bool:
        """Check frontend configuration for API URLs"""
        print("\n" + "="*80)
        print("FRONTEND CONFIGURATION CHECK")
        print("="*80)

        config_file = self.config["frontend_dir"] / "src" / "config.js"
        if not config_file.exists():
            self._log_issue("Frontend config file not found", "high")
            return False

        try:
            content = config_file.read_text()
            issues_found = False

            # Check for API base URL
            if "API_BASE_URL" not in content and "apiUrl" not in content:
                self._log_issue(
                    "API base URL not configured in frontend",
                    "critical",
                    {"file": str(config_file)}
                )
                issues_found = True
            else:
                print("✅ API base URL configured")

            # Check for KPI-related configuration
            if "kpi" not in content.lower():
                self._log_issue(
                    "No KPI-related configuration found",
                    "medium",
                    {"file": str(config_file)}
                )
                issues_found = True
            else:
                print("✅ KPI configuration found")

            # Check for WebSocket configuration
            if "websocket" not in content.lower() and "ws://" not in content:
                self._log_issue(
                    "WebSocket configuration not found",
                    "medium",
                    {"file": str(config_file)}
                )
                issues_found = True
            else:
                print("✅ WebSocket configuration found")

            return not issues_found
        except Exception as e:
            self._log_issue(
                f"Error reading config file: {e}",
                "high",
                {"file": str(config_file)}
            )
            return False

    def check_frontend_kpi_selectors(self) -> bool:
        """Check if frontend has KPI-related DOM elements"""
        print("\n" + "="*80)
        print("FRONTEND KPI SELECTORS CHECK")
        print("="*80)

        index_file = self.config["frontend_dir"] / "dist" / "index.html"
        if not index_file.exists():
            self._log_issue("Frontend index.html not found", "high")
            return False

        try:
            content = index_file.read_text()
            found_selectors = []

            for selector in self.config["common_kpi_selectors"]:
                if selector in content:
                    found_selectors.append(selector)
                    print(f"✅ Found selector: {selector}")

            if not found_selectors:
                self._log_issue(
                    "No KPI-related DOM selectors found in index.html",
                    "high",
                    {"file": str(index_file)}
                )
                return False

            return True
        except Exception as e:
            self._log_issue(
                f"Error reading index.html: {e}",
                "high",
                {"file": str(index_file)}
            )
            return False

    def check_websocket_connection(self) -> bool:
        """Check if WebSocket connection can be established"""
        print("\n" + "="*80)
        print("WEBSOCKET CONNECTION CHECK")
        print("="*80)

        try:
            import websocket
            ws_url = f"ws://127.0.0.1:8000/market-stream"

            print(f"🔍 Testing WebSocket connection to {ws_url}...")
            ws = websocket.create_connection(ws_url, timeout=5)
            print("✅ WebSocket connection established")

            # Wait for a message to verify it's working
            try:
                message = ws.recv()
                print(f"✅ Received message: {message[:100]}...")
                ws.close()
                return True
            except:
                print("⚠️  WebSocket connected but no messages received")
                ws.close()
                return True

        except ImportError:
            self._log_issue(
                "'websocket-client' package not installed",
                "medium",
                {"package": "websocket-client"}
            )
            return False
        except Exception as e:
            self._log_issue(
                f"WebSocket connection failed: {e}",
                "high",
                {"url": ws_url}
            )
            return False

    def check_kpi_data_flow(self) -> bool:
        """Check the complete KPI data flow from backend to frontend"""
        print("\n" + "="*80)
        print("KPI DATA FLOW CHECK")
        print("="*80)

        # 1. Check backend KPI endpoints
        try:
            response = requests.get(f"{self.config['backend_url']}/api/v1/kpi", timeout=5)
            if response.status_code == 200:
                kpi_data = response.json()
                print(f"✅ Backend KPI endpoint working ({len(kpi_data)} keys)")
            else:
                self._log_issue(
                    f"Backend KPI endpoint returned status {response.status_code}",
                    "high"
                )
                return False
        except Exception as e:
            self._log_issue(
                f"Backend KPI endpoint not accessible: {e}",
                "high"
            )
            return False

        # 2. Check WebSocket KPI updates
        try:
            import websocket
            ws_url = f"ws://127.0.0.1:8000/market-stream"
            ws = websocket.create_connection(ws_url, timeout=5)

            # Wait for a KPI update message
            for _ in range(3):  # Try 3 times
                try:
                    message = ws.recv()
                    data = json.loads(message)
                    if data.get("type") == "KPI_UPDATE":
                        print("✅ WebSocket KPI updates working")
                        ws.close()
                        return True
                except:
                    time.sleep(1)
                    continue

            self._log_issue(
                "No KPI_UPDATE messages received via WebSocket",
                "medium"
            )
            ws.close()
            return False
        except Exception as e:
            self._log_issue(
                f"WebSocket KPI check failed: {e}",
                "medium"
            )
            return False

    def auto_fix_common_issues(self):
        """Attempt to automatically fix common issues"""
        print("\n" + "="*80)
        print("AUTO-FIX ATTEMPTS")
        print("="*80)

        # Fix 1: Start backend if not running
        if not self.check_backend_connectivity():
            if self.start_backend():
                time.sleep(2)  # Give it time to start
            else:
                print("⚠️  Could not start backend automatically")

        # Fix 2: Build frontend if missing
        if not self.check_frontend_files():
            if self.build_frontend():
                time.sleep(2)  # Give it time to build
            else:
                print("⚠️  Could not build frontend automatically")

        # Fix 3: Check and fix frontend config
        if not self.check_frontend_config():
            config_file = self.config["frontend_dir"] / "src" / "config.js"
            if config_file.exists():
                content = config_file.read_text()

                # Add API base URL if missing
                if "API_BASE_URL" not in content and "apiUrl" not in content:
                    new_content = content.replace(
                        "export default {",
                        "export default {\n  API_BASE_URL: 'http://127.0.0.1:8000',"
                    )
                    config_file.write_text(new_content)
                    self._log_fix("Added API_BASE_URL to frontend config")

                # Add WebSocket URL if missing
                if "websocket" not in content.lower() and "ws://" not in content:
                    new_content = content.replace(
                        "export default {",
                        "export default {\n  WEBSOCKET_URL: 'ws://127.0.0.1:8000/market-stream',"
                    )
                    config_file.write_text(new_content)
                    self._log_fix("Added WEBSOCKET_URL to frontend config")

        # Fix 4: Install missing dependencies
        try:
            import websocket
        except ImportError:
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "websocket-client"], check=True)
                self._log_fix("Installed websocket-client package")
            except Exception as e:
                self._log_fix(f"Could not install websocket-client: {e}", False)

    def generate_report(self):
        """Generate a comprehensive report"""
        print("\n" + "="*80)
        print("FRONTEND DIAGNOSTIC REPORT")
        print("="*80)

        report = {
            "timestamp": self.start_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "issues": self.issues,
            "fixes": self.fixes,
            "summary": {
                "issues_found": len(self.issues),
                "fixes_applied": len(self.fixes),
                "critical_issues": len([i for i in self.issues if i["severity"] == "critical"]),
                "high_issues": len([i for i in self.issues if i["severity"] == "high"]),
                "medium_issues": len([i for i in self.issues if i["severity"] == "medium"])
            }
        }

        # Save report
        report_path = self.project_root / "frontend_diagnostic_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"\n✅ Full report saved to: {report_path}")

        # Print summary
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print(f"Issues Found: {report['summary']['issues_found']}")
        print(f"  - Critical: {report['summary']['critical_issues']}")
        print(f"  - High: {report['summary']['high_issues']}")
        print(f"  - Medium: {report['summary']['medium_issues']}")
        print(f"Fixes Applied: {report['summary']['fixes_applied']}")
        print(f"Report Saved To: {report_path}")

        return report

    def run_full_diagnosis(self):
        """Run complete diagnosis and auto-fix"""
        print("="*80)
        print("FRONTEND POPULATION DIAGNOSTIC TOOL")
        print("="*80)
        print(f"Project Root: {self.project_root}")
        print(f"Starting diagnosis at: {self.start_time}\n")

        # Run all checks
        self.check_backend_connectivity()
        self.check_required_api_endpoints()
        self.check_frontend_files()
        self.check_frontend_config()
        self.check_frontend_kpi_selectors()
        self.check_websocket_connection()
        self.check_kpi_data_flow()

        # Attempt auto-fixes
        self.auto_fix_common_issues()

        # Re-run checks after fixes
        print("\n" + "="*80)
        print("POST-FIX VERIFICATION")
        print("="*80)
        self.check_backend_connectivity()
        self.check_required_api_endpoints()
        self.check_websocket_connection()
        self.check_kpi_data_flow()

        # Generate report
        return self.generate_report()

def main():
    diagnoser = FrontendDiagnoser()
    diagnoser.run_full_diagnosis()

if __name__ == "__main__":
    main()