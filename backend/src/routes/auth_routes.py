import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from wristband.fastapi_auth import (
    CallbackData,
    CallbackResult,
    LogoutConfig,
    RedirectRequiredCallbackResult,
    SessionResponse,
    TokenResponse,
    get_session,
)

from auth.wristband import require_session_auth, wristband_auth
from models.schemas import MySession

router = APIRouter()
logger = logging.getLogger(__name__)


# WRISTBAND_TOUCHPOINT: Login Endpoint
@router.get("/login")
async def login(request: Request) -> Response:
    # Construct the authorize request URL and redirect to the Wristband Authorize Endpoint
    return await wristband_auth.login(request)


def resolve_redirect_url(request: Request, callback_data: CallbackData) -> str:
    # Send the user to their return URL if there is one, otherwise to the home page.
    return callback_data.return_url or "http://localhost:6001/home"


# WRISTBAND_TOUCHPOINT: Callback Endpoint
@router.get("/callback")
async def callback(request: Request, session: MySession = Depends(get_session)) -> Response:
    # Get callback result
    callback_result: CallbackResult = await wristband_auth.callback(request, resolve_redirect_url)

    # If redirect required, return the response that redirects back to the Login Endpoint
    if isinstance(callback_result, RedirectRequiredCallbackResult):
        logger.info(f"Reason for Callback redirect required: {callback_result.reason}")
        return callback_result.response

    # Create a session for the authenticated user.
    session.from_callback(callback_data=callback_result.callback_data, custom_fields={"custom_field": "example"})

    # Return the callback response that redirects to your app.
    return callback_result.response


# WRISTBAND_TOUCHPOINT: Logout Endpoint
@router.get("/logout")
async def logout(request: Request, session: MySession = Depends(get_session)) -> Response:
    # Get all necessary session data needed to perform logout
    logout_config = LogoutConfig(
        refresh_token=session.refresh_token,
        tenant_custom_domain=session.tenant_custom_domain,
        tenant_name=session.tenant_name,
    )

    # Delete the session and CSRF cookies.
    session.clear()

    # Log out the user and redirect to the Wristband Logout Endpoint
    return await wristband_auth.logout(request, logout_config)


# WRISTBAND_TOUCHPOINT: Session Endpoint
@router.get("/session")
async def get_session_response(session: MySession = Depends(require_session_auth)) -> SessionResponse:
    try:
        return session.get_session_response(
            metadata={
                "isAuthenticated": session.is_authenticated,
                "tenantName": session.tenant_name,
                "identityProviderName": session.identity_provider_name,
                "customField": session.custom_field,
            }
        )
    except Exception as e:
        logger.exception(f"Unexpected Get Session Endpoint error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


# WRISTBAND_TOUCHPOINT: Token Endpoint
@router.get("/token")
async def get_token_response(session: MySession = Depends(require_session_auth)) -> TokenResponse:
    try:
        return session.get_token_response()
    except Exception as e:
        logger.exception(f"Unexpected Get Token Endpoint error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
