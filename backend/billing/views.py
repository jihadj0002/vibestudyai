from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import BillingError
from .serializers import (
    CreditTransactionSerializer,
    PlanSerializer,
    PlanSwitchSerializer,
    SubscriptionSerializer,
    UsageRecordSerializer,
    WalletSerializer,
)
from .services import (
    change_plan,
    ensure_account,
    get_subscription,
    get_wallet,
    list_active_plans,
)


@extend_schema(responses=WalletSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def wallet_view(request):
    wallet = get_wallet(request.user)
    return Response(WalletSerializer(wallet, context={"request": request}).data)


@extend_schema(responses=UsageRecordSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def usage_view(request):
    ensure_account(request.user)
    queryset = request.user.usage_records.select_related("ai_request").order_by(
        "-created_at", "-id"
    )
    return Response(UsageRecordSerializer(queryset, many=True).data)


@extend_schema(responses=CreditTransactionSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def transactions_view(request):
    ensure_account(request.user)
    queryset = request.user.credit_transactions.order_by("-created_at", "-id")
    return Response(CreditTransactionSerializer(queryset, many=True).data)


@extend_schema(responses=PlanSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def plans_view(request):
    plans = list_active_plans()
    return Response(PlanSerializer(plans, many=True).data)


@extend_schema(
    methods=["GET"],
    responses=SubscriptionSerializer,
)
@extend_schema(
    methods=["POST"],
    request=PlanSwitchSerializer,
    responses={
        200: WalletSerializer,
        400: OpenApiResponse(description="Unknown or inactive plan."),
    },
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def subscription_view(request):
    if request.method == "GET":
        subscription = get_subscription(request.user)
        return Response(SubscriptionSerializer(subscription).data)

    serializer = PlanSwitchSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        change_plan(request.user, serializer.validated_data["plan"])
    except BillingError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    wallet = get_wallet(request.user)
    return Response(WalletSerializer(wallet, context={"request": request}).data)
