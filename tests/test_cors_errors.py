from httpx import ASGITransport, AsyncClient

from app.main import CorsFastAPI, settings


async def test_unhandled_errors_keep_cors_for_allowed_origins(monkeypatch):
    origin = "https://staff.ignition-edutech.com"
    monkeypatch.setattr(settings, "CORS_ORIGINS", [origin])
    monkeypatch.setattr(settings, "CORS_ORIGIN_REGEX", None)
    application = CorsFastAPI()

    @application.get("/failure")
    async def failure():
        raise RuntimeError("Synthetic server failure")

    transport = ASGITransport(app=application, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/failure", headers={"Origin": origin})
        assert response.status_code == 500
        assert response.headers["access-control-allow-origin"] == origin
        assert response.headers["access-control-allow-credentials"] == "true"
        assert "Synthetic server failure" not in response.text

        denied = await client.get("/failure", headers={"Origin": "https://untrusted.example"})
        assert denied.status_code == 500
        assert "access-control-allow-origin" not in denied.headers

        preflight = await client.options(
            "/failure",
            headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == origin
