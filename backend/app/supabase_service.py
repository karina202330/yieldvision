import os
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx

logger = logging.getLogger(__name__)


class SupabaseService:
    """
    Centralized Supabase PostgREST & Auth client for the FastAPI backend.
    Reads credentials strictly from environment variables (backend/.env).
    """

    def __init__(self) -> None:
        self._client = httpx.Client(timeout=10.0)

    @property
    def url(self) -> str:
        return (os.getenv("SUPABASE_URL") or "").strip().rstrip("/")

    @property
    def anon_key(self) -> str:
        return (os.getenv("SUPABASE_KEY") or "").strip()

    @property
    def service_role_key(self) -> str:
        return (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or "").strip()

    @property
    def active_key(self) -> str:
        if self.has_service_role():
            return self.service_role_key
        return self.anon_key

    def is_configured(self) -> bool:
        return _is_valid_config(self.url, self.anon_key or self.service_role_key)

    def has_service_role(self) -> bool:
        return bool(
            self.service_role_key
            and "your_supabase" not in self.service_role_key
            and "YOUR_" not in self.service_role_key
        )

    def _headers(self, user_token: Optional[str] = None, prefer: Optional[str] = None) -> Dict[str, str]:
        api_key = self.active_key
        bearer = self.service_role_key if self.has_service_role() else (user_token or api_key)
        headers = {
            "apikey": api_key,
            "Authorization": f"Bearer {bearer}",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    def verify_user_token(self, token: Optional[str]) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Verifies a Supabase JWT access token server-side via /auth/v1/user.
        Never trusts client-supplied user IDs without token verification.
        """
        if not token:
            return False, None, "Missing bearer token"
        if not self.is_configured():
            return False, None, "Supabase is not configured"
        try:
            resp = self._client.get(
                f"{self.url}/auth/v1/user",
                headers={
                    "apikey": self.anon_key or self.active_key,
                    "Authorization": f"Bearer {token}",
                },
            )
            if resp.status_code == 200:
                user_data = resp.json()
                if isinstance(user_data, dict) and user_data.get("id"):
                    return True, user_data, None
            return False, None, "Invalid or expired Supabase auth token"
        except Exception as exc:
            logger.warning("Supabase token verification failed: %s", exc)
            return False, None, "Unable to verify Supabase auth token"

    def check_health(self) -> Dict[str, Any]:
        credentials_configured = self.is_configured()
        service_role_configured = self.has_service_role()

        if not credentials_configured:
            return {
                "configured": False,
                "credentials_configured": False,
                "project_reachable": False,
                "connected": False,
                "tables_available": False,
                "has_tables": False,
                "service_role_configured": False,
                "read_capable": False,
                "write_capable": False,
                "tables": {"predictions": False, "scenarios": False, "datasets": False},
                "project_url": None,
                "message": "SUPABASE_URL or SUPABASE_KEY is missing in backend/.env",
                "schema_file": "supabase_schema.sql",
            }

        project_reachable = False
        tables_status = {"predictions": False, "scenarios": False, "datasets": False}
        read_capable = False

        try:
            # Check project reachability via Auth health endpoint
            auth_resp = self._client.get(
                f"{self.url}/auth/v1/health",
                headers={"apikey": self.anon_key or self.active_key},
            )
            if auth_resp.status_code < 500:
                project_reachable = True

            # Check each required table
            for tbl in ("predictions", "scenarios", "datasets"):
                r = self._client.get(
                    f"{self.url}/rest/v1/{tbl}",
                    params={"select": "id", "limit": "1"},
                    headers=self._headers(),
                )
                if r.status_code in (200, 206):
                    project_reachable = True
                    tables_status[tbl] = True
                elif r.status_code in (401, 403, 404):
                    project_reachable = True
                    tables_status[tbl] = False

            tables_available = all(tables_status.values())
            read_capable = tables_status["predictions"]
            # Write capability under strict RLS requires service_role on backend
            # (or an authenticated user JWT per request)
            write_capable = bool(tables_available and service_role_configured)

            if tables_available and write_capable:
                msg = "Supabase connected, all tables ready, and backend read/write enabled"
            elif tables_available:
                msg = "Supabase connected and tables ready (configure SUPABASE_SERVICE_ROLE_KEY for unauthenticated backend writes)"
            elif project_reachable:
                missing = [k for k, v in tables_status.items() if not v]
                msg = f"Supabase reachable, missing tables: {', '.join(missing)}. Execute supabase_schema.sql in Supabase SQL Editor."
            else:
                msg = "Unable to reach Supabase project"

            return {
                "configured": True,
                "credentials_configured": True,
                "project_reachable": project_reachable,
                "connected": project_reachable,
                "tables_available": tables_available,
                "has_tables": tables_available,
                "service_role_configured": service_role_configured,
                "read_capable": read_capable,
                "write_capable": write_capable,
                "tables": tables_status,
                "project_url": self.url,
                "message": msg,
                "schema_file": "supabase_schema.sql",
            }
        except Exception as exc:
            logger.warning("Supabase health check failed: %s", exc)
            return {
                "configured": True,
                "credentials_configured": True,
                "project_reachable": False,
                "connected": False,
                "tables_available": False,
                "has_tables": False,
                "service_role_configured": service_role_configured,
                "read_capable": False,
                "write_capable": False,
                "tables": tables_status,
                "project_url": self.url,
                "message": "Unable to reach Supabase REST API",
                "schema_file": "supabase_schema.sql",
            }

    # ==========================================================================
    # PREDICTIONS
    # ==========================================================================
    def save_prediction(
        self,
        record: Dict[str, Any],
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        if not self.is_configured():
            return False, "Supabase is not configured in backend/.env"

        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "id": record["id"],
            "user_id": user_id,
            "prediction_date": record.get("prediction_date") or now_iso,
            "timestamp": record["timestamp"],
            "crop": record["crop"],
            "location": record["location"],
            "district": record.get("district"),
            "season": record["season"],
            "year": record["year"],
            "predicted_yield": record["predicted_yield"],
            "unit": record.get("unit", "Quintal/Acre"),
            "confidence": record["confidence"],
            "model_used": record["model_used"],
            "climate_state": record["climate_state"],
            "risk_level": record["risk_level"],
            "inputs_json": record["inputs"],
            "model_outputs_json": record["model_outputs"],
            "feature_importance_json": record["feature_importance"],
            "insights_json": record["insights"],
            "status": record.get("status", "Active"),
        }

        try:
            resp = self._client.post(
                f"{self.url}/rest/v1/predictions",
                json=payload,
                headers=self._headers(
                    user_token=user_token,
                    prefer="return=representation,resolution=merge-duplicates",
                ),
            )
            if resp.status_code in (200, 201):
                rows = resp.json() if resp.text else []
                if isinstance(rows, list) and len(rows) > 0:
                    return True, None
                return False, "Supabase did not confirm inserted prediction row"
            return False, self._format_error(resp)
        except Exception as exc:
            logger.warning("Supabase save_prediction error: %s", exc)
            return False, f"Supabase request failed: {type(exc).__name__}"

    def get_predictions(
        self,
        crop: Optional[str] = None,
        location: Optional[str] = None,
        season: Optional[str] = None,
        climate: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: str = "prediction_date",
        sort_order: str = "desc",
        limit: int = 50,
        offset: int = 0,
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, List[Dict[str, Any]], int, Optional[str]]:
        if not self.is_configured():
            return False, [], 0, "Supabase is not configured"

        allowed_sort = {
            "timestamp": "timestamp",
            "prediction_date": "prediction_date",
            "created_at": "created_at",
            "predicted_yield": "predicted_yield",
            "confidence": "confidence",
        }
        order_col = allowed_sort.get(sort_by, "prediction_date")
        order_dir = "asc" if sort_order.lower() == "asc" else "desc"

        params: List[Tuple[str, str]] = [
            ("select", "*"),
            ("order", f"{order_col}.{order_dir}"),
            ("limit", str(limit)),
            ("offset", str(offset)),
        ]
        # Enforce ownership scoping even when backend uses service_role
        if user_id:
            params.append(("or", f"(user_id.eq.{user_id},user_id.is.null)"))
        else:
            params.append(("user_id", "is.null"))

        if crop and crop != "All":
            params.append(("crop", f"eq.{crop}"))
        if location and location != "All":
            params.append(("location", f"eq.{location}"))
        if season and season != "All":
            params.append(("season", f"eq.{season}"))
        if climate and climate != "All":
            params.append(("climate_state", f"eq.{climate}"))
        if search:
            s = search.replace(",", " ").strip()
            params.append(("or", f"(id.ilike.*{s}*,location.ilike.*{s}*,district.ilike.*{s}*)"))

        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/predictions",
                params=params,
                headers=self._headers(user_token=user_token, prefer="count=exact"),
            )
            if resp.status_code not in (200, 206):
                return False, [], 0, self._format_error(resp)

            rows = resp.json()
            total = len(rows)
            content_range = resp.headers.get("Content-Range", "")
            if "/" in content_range:
                try:
                    total = int(content_range.split("/")[-1])
                except ValueError:
                    pass

            formatted = [self._format_prediction_row(r) for r in rows]
            return True, formatted, total, None
        except Exception as exc:
            logger.warning("Supabase get_predictions error: %s", exc)
            return False, [], 0, f"Supabase request failed: {type(exc).__name__}"

    def get_prediction_by_id(
        self,
        prediction_id: str,
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        if not self.is_configured():
            return False, None, "Supabase is not configured"
        params: List[Tuple[str, str]] = [
            ("id", f"eq.{prediction_id}"),
            ("select", "*"),
            ("limit", "1"),
        ]
        if user_id:
            params.append(("or", f"(user_id.eq.{user_id},user_id.is.null)"))
        else:
            params.append(("user_id", "is.null"))

        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/predictions",
                params=params,
                headers=self._headers(user_token=user_token),
            )
            if resp.status_code != 200:
                return False, None, self._format_error(resp)
            rows = resp.json()
            if not rows:
                return True, None, None
            return True, self._format_prediction_row(rows[0]), None
        except Exception as exc:
            logger.warning("Supabase get_prediction_by_id error: %s", exc)
            return False, None, f"Supabase request failed: {type(exc).__name__}"

    def get_prediction_owner(self, prediction_id: str, user_token: Optional[str] = None) -> Tuple[bool, Optional[str], bool, Optional[str]]:
        """Returns (ok, owner_user_id, exists, error)."""
        if not self.is_configured():
            return False, None, False, "Supabase is not configured"
        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/predictions",
                params={"id": f"eq.{prediction_id}", "select": "id,user_id", "limit": "1"},
                headers=self._headers(user_token=user_token),
            )
            if resp.status_code != 200:
                return False, None, False, self._format_error(resp)
            rows = resp.json()
            if not rows:
                return True, None, False, None
            return True, rows[0].get("user_id"), True, None
        except Exception as exc:
            return False, None, False, f"Supabase request failed: {type(exc).__name__}"

    def delete_prediction(
        self,
        prediction_id: str,
        user_id: str,
        user_token: Optional[str] = None,
    ) -> Tuple[bool, bool, Optional[str]]:
        """Deletes a prediction only when owned by verified user_id."""
        if not self.is_configured():
            return False, False, "Supabase is not configured"
        try:
            resp = self._client.delete(
                f"{self.url}/rest/v1/predictions",
                params={"id": f"eq.{prediction_id}", "user_id": f"eq.{user_id}"},
                headers=self._headers(user_token=user_token, prefer="return=representation"),
            )
            if resp.status_code not in (200, 204):
                return False, False, self._format_error(resp)
            deleted = resp.json() if resp.text else []
            return True, len(deleted) > 0, None
        except Exception as exc:
            logger.warning("Supabase delete_prediction error: %s", exc)
            return False, False, f"Supabase request failed: {type(exc).__name__}"

    # ==========================================================================
    # SCENARIOS
    # ==========================================================================
    def save_scenario(
        self,
        record: Dict[str, Any],
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        if not self.is_configured():
            return False, "Supabase is not configured"
        payload = {
            "id": record["id"],
            "user_id": user_id,
            "prediction_id": record.get("prediction_id"),
            "name": record["name"],
            "timestamp": record["timestamp"],
            "crop": record["crop"],
            "predicted_yield": record["predicted_yield"],
            "delta_yield": record["delta_yield"],
            "delta_percent": record["delta_percent"],
            "confidence": record["confidence"],
            "risk_level": record["risk_level"],
            "parameters_json": record["parameters"],
        }
        try:
            resp = self._client.post(
                f"{self.url}/rest/v1/scenarios",
                json=payload,
                headers=self._headers(user_token=user_token, prefer="return=representation"),
            )
            if resp.status_code in (200, 201):
                rows = resp.json() if resp.text else []
                if isinstance(rows, list) and len(rows) > 0:
                    return True, None
                return False, "Supabase did not confirm inserted scenario row"
            return False, self._format_error(resp)
        except Exception as exc:
            logger.warning("Supabase save_scenario error: %s", exc)
            return False, f"Supabase request failed: {type(exc).__name__}"

    def get_scenarios(
        self,
        limit: int = 50,
        offset: int = 0,
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, List[Dict[str, Any]], Optional[str]]:
        if not self.is_configured():
            return False, [], "Supabase is not configured"
        params: List[Tuple[str, str]] = [
            ("select", "*"),
            ("order", "created_at.desc"),
            ("limit", str(limit)),
            ("offset", str(offset)),
        ]
        if user_id:
            params.append(("or", f"(user_id.eq.{user_id},user_id.is.null)"))
        else:
            params.append(("user_id", "is.null"))
        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/scenarios",
                params=params,
                headers=self._headers(user_token=user_token),
            )
            if resp.status_code != 200:
                return False, [], self._format_error(resp)
            rows = resp.json()
            return True, [self._format_scenario_row(r) for r in rows], None
        except Exception as exc:
            logger.warning("Supabase get_scenarios error: %s", exc)
            return False, [], f"Supabase request failed: {type(exc).__name__}"

    def get_scenario_by_id(
        self,
        scenario_id: str,
        user_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        if not self.is_configured():
            return False, None, "Supabase is not configured"
        params: List[Tuple[str, str]] = [
            ("id", f"eq.{scenario_id}"),
            ("select", "*"),
            ("limit", "1"),
        ]
        if user_id:
            params.append(("or", f"(user_id.eq.{user_id},user_id.is.null)"))
        else:
            params.append(("user_id", "is.null"))
        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/scenarios",
                params=params,
                headers=self._headers(user_token=user_token),
            )
            if resp.status_code != 200:
                return False, None, self._format_error(resp)
            rows = resp.json()
            if not rows:
                return True, None, None
            return True, self._format_scenario_row(rows[0]), None
        except Exception as exc:
            logger.warning("Supabase get_scenario_by_id error: %s", exc)
            return False, None, f"Supabase request failed: {type(exc).__name__}"

    def delete_scenario(
        self,
        scenario_id: str,
        user_id: str,
        user_token: Optional[str] = None,
    ) -> Tuple[bool, bool, Optional[str]]:
        if not self.is_configured():
            return False, False, "Supabase is not configured"
        try:
            resp = self._client.delete(
                f"{self.url}/rest/v1/scenarios",
                params={"id": f"eq.{scenario_id}", "user_id": f"eq.{user_id}"},
                headers=self._headers(user_token=user_token, prefer="return=representation"),
            )
            if resp.status_code not in (200, 204):
                return False, False, self._format_error(resp)
            deleted = resp.json() if resp.text else []
            return True, len(deleted) > 0, None
        except Exception as exc:
            logger.warning("Supabase delete_scenario error: %s", exc)
            return False, False, f"Supabase request failed: {type(exc).__name__}"

    @staticmethod
    def _format_scenario_row(r: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "user_id": r.get("user_id"),
            "prediction_id": r.get("prediction_id"),
            "name": r["name"],
            "timestamp": r["timestamp"],
            "created_at": r.get("created_at"),
            "crop": r["crop"],
            "predicted_yield": r["predicted_yield"],
            "delta_yield": r["delta_yield"],
            "delta_percent": r["delta_percent"],
            "confidence": r["confidence"],
            "risk_level": r["risk_level"],
            "parameters": r.get("parameters_json") or {},
        }

    # ==========================================================================
    # DATASETS METADATA
    # ==========================================================================
    def get_datasets(self) -> Tuple[bool, List[Dict[str, Any]], Optional[str]]:
        if not self.is_configured():
            return False, [], "Supabase is not configured"
        try:
            resp = self._client.get(
                f"{self.url}/rest/v1/datasets",
                params={"select": "*", "order": "upload_date.desc"},
                headers=self._headers(),
            )
            if resp.status_code != 200:
                return False, [], self._format_error(resp)
            rows = resp.json()
            return True, [self._format_dataset_row(r) for r in rows], None
        except Exception as exc:
            logger.warning("Supabase get_datasets error: %s", exc)
            return False, [], f"Supabase request failed: {type(exc).__name__}"

    def save_dataset(self, record: Dict[str, Any], user_token: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        if not self.is_configured():
            return False, "Supabase is not configured"
        payload = {
            "id": record["id"],
            "name": record["name"],
            "source": record["source"],
            "upload_date": record["upload_date"],
            "row_count": record["row_count"],
            "column_count": record["column_count"],
            "missing_values": record.get("missing_values", 0),
            "status": record["status"],
            "version": record.get("version", "v1.0"),
            "columns_json": record["columns"],
            "preview_json": record["preview"],
        }
        try:
            resp = self._client.post(
                f"{self.url}/rest/v1/datasets",
                json=payload,
                headers=self._headers(
                    user_token=user_token,
                    prefer="return=representation,resolution=merge-duplicates",
                ),
            )
            if resp.status_code in (200, 201):
                return True, None
            return False, self._format_error(resp)
        except Exception as exc:
            logger.warning("Supabase save_dataset error: %s", exc)
            return False, f"Supabase request failed: {type(exc).__name__}"

    def update_dataset(
        self, dataset_id: str, updates: Dict[str, Any], user_token: Optional[str] = None
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        if not self.is_configured():
            return False, None, "Supabase is not configured"
        try:
            resp = self._client.patch(
                f"{self.url}/rest/v1/datasets",
                params={"id": f"eq.{dataset_id}"},
                json=updates,
                headers=self._headers(user_token=user_token, prefer="return=representation"),
            )
            if resp.status_code != 200:
                return False, None, self._format_error(resp)
            rows = resp.json()
            if not rows:
                return True, None, None
            return True, self._format_dataset_row(rows[0]), None
        except Exception as exc:
            logger.warning("Supabase update_dataset error: %s", exc)
            return False, None, f"Supabase request failed: {type(exc).__name__}"

    def delete_dataset(self, dataset_id: str, user_token: Optional[str] = None) -> Tuple[bool, bool, Optional[str]]:
        if not self.is_configured():
            return False, False, "Supabase is not configured"
        try:
            resp = self._client.delete(
                f"{self.url}/rest/v1/datasets",
                params={"id": f"eq.{dataset_id}"},
                headers=self._headers(user_token=user_token, prefer="return=representation"),
            )
            if resp.status_code not in (200, 204):
                return False, False, self._format_error(resp)
            deleted = resp.json() if resp.text else []
            return True, len(deleted) > 0, None
        except Exception as exc:
            logger.warning("Supabase delete_dataset error: %s", exc)
            return False, False, f"Supabase request failed: {type(exc).__name__}"

    @staticmethod
    def _format_prediction_row(r: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "user_id": r.get("user_id"),
            "timestamp": r["timestamp"],
            "prediction_date": r.get("prediction_date") or r.get("created_at"),
            "created_at": r.get("created_at"),
            "crop": r["crop"],
            "location": r["location"],
            "district": r.get("district"),
            "season": r["season"],
            "year": r["year"],
            "predicted_yield": r["predicted_yield"],
            "unit": r.get("unit", "Quintal/Acre"),
            "confidence": r["confidence"],
            "model_used": r["model_used"],
            "climate_state": r["climate_state"],
            "risk_level": r["risk_level"],
            "inputs": r.get("inputs_json") or {},
            "model_outputs": r.get("model_outputs_json") or {},
            "feature_importance": r.get("feature_importance_json") or [],
            "insights": r.get("insights_json") or {},
            "status": r.get("status", "Active"),
        }

    @staticmethod
    def _format_dataset_row(r: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "name": r["name"],
            "source": r["source"],
            "upload_date": r["upload_date"],
            "row_count": r["row_count"],
            "column_count": r["column_count"],
            "missing_values": r["missing_values"],
            "status": r["status"],
            "version": r["version"],
            "columns": r.get("columns_json") or [],
            "preview": r.get("preview_json") or [],
            "created_at": r.get("created_at"),
        }

    @staticmethod
    def _format_error(resp: httpx.Response) -> str:
        try:
            data = resp.json()
            code = data.get("code", "")
            msg = data.get("message", resp.text[:200])
            if code == "PGRST205":
                return "Supabase table not found. Execute supabase_schema.sql in Supabase SQL Editor."
            if resp.status_code in (401, 403) or code == "42501":
                return "Supabase RLS policy rejected write. Sign in or configure SUPABASE_SERVICE_ROLE_KEY in backend/.env."
            return f"Supabase error ({resp.status_code}): {msg}"
        except Exception:
            return f"Supabase error (HTTP {resp.status_code})"


def _is_valid_config(url: str, key: str) -> bool:
    return bool(
        url
        and key
        and url.startswith("https://")
        and "your-project-ref" not in url
        and "your_supabase" not in key
    )


supabase_service = SupabaseService()
