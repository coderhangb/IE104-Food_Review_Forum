from django.db import transaction
from django.db.models import F, Q
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import SAFE_METHODS, AllowAny
from .permissions import ChuSoHuuHoacQuanTri, LaQuanTriVien, la_quan_tri

from rest_framework import generics

from .serializers import DangNhapSerializer
from .serializers import DangKySerializer
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from rest_framework.authtoken.models import Token

from rest_framework.permissions import AllowAny, IsAuthenticated

from rest_framework import filters, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    BaiReview,
    BaiReviewYeuThich,
    BaoCao,
    BinhLuan,
    ChamDiem,
    HinhAnh,
    LuotThich,
    LuotThichBinhLuan,
    NguoiDung,
    NhaHang,
    QuanYeuThich,
    TheMonAn,
    TheoDoi,
)
from .serializers import (
    BaiReviewSerializer,
    BaiReviewYeuThichSerializer,
    BaoCaoSerializer,
    BinhLuanSerializer,
    ChamDiemSerializer,
    HinhAnhSerializer,
    LuotThichSerializer,
    NguoiDungSerializer,
    NhaHangSerializer,
    QuanYeuThichSerializer,
    TheMonAnSerializer,
    TheoDoiSerializer,
)


class NguoiDungViewSet(viewsets.ModelViewSet):

    queryset = NguoiDung.objects.all().order_by("-ngay_tao")
    serializer_class = NguoiDungSerializer

    permission_classes = [LaQuanTriVien]

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["username", "ho_ten", "email"]
    ordering_fields = ["ngay_tao", "username"]


class NhaHangViewSet(viewsets.ModelViewSet):

    queryset = NhaHang.objects.all()
    serializer_class = NhaHangSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["ten_quan", "dia_chi", "quan_huyen", "thanh_pho"]
    ordering_fields = ["ten_quan", "gia_tu", "ngay_tao"]

    def get_queryset(self):
        queryset = super().get_queryset()
        loai_am_thuc = self.request.query_params.get("loai_am_thuc")

        if loai_am_thuc:
            queryset = queryset.filter(loai_am_thuc=loai_am_thuc)

        return queryset

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        if self.action == "create":
            return [IsAuthenticated()]
        return [LaQuanTriVien()]


class TheMonAnViewSet(viewsets.ModelViewSet):

    queryset = TheMonAn.objects.all()
    serializer_class = TheMonAnSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["ten_the"]

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        if self.action == "create":
            return [IsAuthenticated()]
        return [LaQuanTriVien()]


class BaiReviewViewSet(viewsets.ModelViewSet):

    queryset = BaiReview.objects.select_related(
        "nguoi_dung",
        "nha_hang",
    ).prefetch_related(
        "the_mon_an",
        "hinh_anh",
        "binh_luan",
        "danh_sach_luot_thich",
        "danh_sach_cham_diem__nguoi_dung",
    )
    serializer_class = BaiReviewSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["tieu_de", "noi_dung", "nha_hang__ten_quan"]
    ordering_fields = ["ngay_tao", "diem_trung_binh", "luot_thich"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not la_quan_tri(user):
            if user.is_authenticated:
                queryset = queryset.filter(Q(trang_thai="da_dang") | Q(nguoi_dung=user))
            else:
                queryset = queryset.filter(trang_thai="da_dang")

        nha_hang_id = self.request.query_params.get("nha_hang")
        if nha_hang_id:
            queryset = queryset.filter(nha_hang_id=nha_hang_id)

        nguoi_dung_id = self.request.query_params.get("nguoi_dung")
        if nguoi_dung_id:
            queryset = queryset.filter(nguoi_dung_id=nguoi_dung_id)

        trang_thai = self.request.query_params.get("trang_thai")
        if trang_thai:
            queryset = queryset.filter(trang_thai=trang_thai)

        loai_am_thuc = self.request.query_params.get("loai_am_thuc")
        if loai_am_thuc:
            queryset = queryset.filter(nha_hang__loai_am_thuc=loai_am_thuc)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated],
    )
    def thich(self, request, pk=None):
        bai = self.get_object()
        luot_thich, vua_tao = LuotThich.objects.get_or_create(
            nguoi_dung=request.user,
            bai_review=bai,
        )

        if not vua_tao:
            luot_thich.delete()

        so_luot = LuotThich.objects.filter(bai_review=bai).count()
        BaiReview.objects.filter(pk=bai.pk).update(luot_thich=so_luot)
        bai.luot_thich = so_luot

        return Response(
            {
                "da_thich": vua_tao,
                "luot_thich": so_luot,
            }
        )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[LaQuanTriVien],
    )
    def duyet(self, request, pk=None):
        bai = self.get_object()
        bai.trang_thai = BaiReview.TrangThai.DA_DANG
        bai.ly_do_tu_choi = ""
        bai.save(update_fields=["trang_thai", "ly_do_tu_choi"])
        return Response({"trang_thai": bai.trang_thai})

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[LaQuanTriVien],
    )
    def tu_choi(self, request, pk=None):
        bai = self.get_object()
        ly_do = (request.data.get("ly_do_tu_choi") or "").strip()

        bai.trang_thai = BaiReview.TrangThai.BI_TU_CHOI
        bai.ly_do_tu_choi = ly_do or (
            "Bài viết chưa phù hợp với tiêu chuẩn cộng đồng Măm Măm."
        )
        bai.save(update_fields=["trang_thai", "ly_do_tu_choi"])

        return Response(
            {
                "trang_thai": bai.trang_thai,
                "ly_do_tu_choi": bai.ly_do_tu_choi,
            }
        )


class ChamDiemViewSet(viewsets.ModelViewSet):

    queryset = ChamDiem.objects.select_related("bai_review", "nguoi_dung")
    serializer_class = ChamDiemSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()
        bai_review_id = self.request.query_params.get("bai_review")

        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        bai = serializer.validated_data["bai_review"]

        if (
            bai.trang_thai != BaiReview.TrangThai.DA_DANG
            and not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied("Chỉ được chấm điểm bài đã đăng.")

        if ChamDiem.objects.filter(
            bai_review=bai, nguoi_dung=self.request.user
        ).exists():
            raise ValidationError({"chi_tiet": "Bạn đã chấm điểm bài này rồi."})

        serializer.save(nguoi_dung=self.request.user)


class HinhAnhViewSet(viewsets.ModelViewSet):

    queryset = HinhAnh.objects.select_related("bai_review", "nguoi_dung")
    serializer_class = HinhAnhSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()

        if not self.request.user.is_authenticated:
            queryset = queryset.filter(bai_review__trang_thai="da_dang")

        bai_review_id = self.request.query_params.get("bai_review")

        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        bai = serializer.validated_data["bai_review"]

        if (
            not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied(
                "Chỉ người đăng bài mới được tải ảnh lên bài của mình."
            )

        serializer.save(nguoi_dung=self.request.user)


class BinhLuanViewSet(viewsets.ModelViewSet):

    queryset = BinhLuan.objects.select_related(
        "nguoi_dung",
        "bai_review",
        "tra_loi__nguoi_dung",
    ).prefetch_related("danh_sach_luot_thich")
    serializer_class = BinhLuanSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()

        if not self.request.user.is_authenticated:
            queryset = queryset.filter(bai_review__trang_thai="da_dang")

        bai_review_id = self.request.query_params.get("bai_review")
        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated],
    )
    def thich(self, request, pk=None):
        binh_luan = self.get_object()

        with transaction.atomic():
            luot, vua_tao = LuotThichBinhLuan.objects.get_or_create(
                nguoi_dung=request.user,
                binh_luan=binh_luan,
            )

            if vua_tao:
                BinhLuan.objects.filter(pk=binh_luan.pk).update(
                    luot_thich=F("luot_thich") + 1
                )
            else:
                luot.delete()
                BinhLuan.objects.filter(
                    pk=binh_luan.pk,
                    luot_thich__gt=0,
                ).update(luot_thich=F("luot_thich") - 1)

        binh_luan = self.get_queryset().get(pk=binh_luan.pk)

        return Response(self.get_serializer(binh_luan).data)


class LuotThichViewSet(viewsets.ModelViewSet):

    queryset = LuotThich.objects.select_related("nguoi_dung", "bai_review")
    serializer_class = LuotThichSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()

        bai_review_id = self.request.query_params.get("bai_review")
        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        nguoi_dung_id = self.request.query_params.get("nguoi_dung")
        if nguoi_dung_id:
            queryset = queryset.filter(nguoi_dung_id=nguoi_dung_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)


class QuanYeuThichViewSet(viewsets.ModelViewSet):

    queryset = QuanYeuThich.objects.select_related("nguoi_dung", "nha_hang")
    serializer_class = QuanYeuThichSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not la_quan_tri(user):
            if user.is_authenticated:
                queryset = queryset.filter(nguoi_dung=user)
            else:
                return queryset.none()

        nha_hang_id = self.request.query_params.get("nha_hang")
        if nha_hang_id:
            queryset = queryset.filter(nha_hang_id=nha_hang_id)

        nguoi_dung_id = self.request.query_params.get("nguoi_dung")
        if nguoi_dung_id:
            queryset = queryset.filter(nguoi_dung_id=nguoi_dung_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)


class BaiReviewYeuThichViewSet(viewsets.ModelViewSet):

    queryset = BaiReviewYeuThich.objects.select_related(
        "nguoi_dung",
        "bai_review__nguoi_dung",
        "bai_review__nha_hang",
    ).prefetch_related(
        "bai_review__the_mon_an",
        "bai_review__hinh_anh",
        "bai_review__binh_luan",
        "bai_review__danh_sach_luot_thich",
        "bai_review__danh_sach_cham_diem__nguoi_dung",
    )
    serializer_class = BaiReviewYeuThichSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not la_quan_tri(user):
            if user.is_authenticated:
                queryset = queryset.filter(nguoi_dung=user)
            else:
                return queryset.none()

        bai_review_id = self.request.query_params.get("bai_review")
        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)


class TheoDoiViewSet(viewsets.ModelViewSet):

    queryset = TheoDoi.objects.select_related("nguoi_theo_doi", "nguoi_duoc_theo_doi")
    serializer_class = TheoDoiSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()

        nguoi_theo_doi_id = self.request.query_params.get("nguoi_theo_doi")
        if nguoi_theo_doi_id:
            queryset = queryset.filter(nguoi_theo_doi_id=nguoi_theo_doi_id)

        nguoi_duoc_theo_doi_id = self.request.query_params.get("nguoi_duoc_theo_doi")
        if nguoi_duoc_theo_doi_id:
            queryset = queryset.filter(nguoi_duoc_theo_doi_id=nguoi_duoc_theo_doi_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_theo_doi=self.request.user)


class BaoCaoViewSet(viewsets.ModelViewSet):

    queryset = BaoCao.objects.select_related("nguoi_dung", "bai_review")
    serializer_class = BaoCaoSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS or self.action == "create":
            return [IsAuthenticated()]
        return [LaQuanTriVien()]

    def get_queryset(self):
        queryset = super().get_queryset()

        if la_quan_tri(self.request.user):
            return queryset

        return queryset.filter(nguoi_dung=self.request.user)

    def perform_create(self, serializer):
        serializer.save(
            nguoi_dung=self.request.user,
            trang_thai=BaoCao.TrangThai.MOI,
        )


class TongQuanView(APIView):

    permission_classes = [LaQuanTriVien]

    def get(self, request):
        du_lieu = {
            "nguoi_dung": NguoiDung.objects.count(),
            "nha_hang": NhaHang.objects.count(),
            "the_mon_an": TheMonAn.objects.count(),
            "bai_review": BaiReview.objects.count(),
            "cham_diem": ChamDiem.objects.count(),
            "hinh_anh": HinhAnh.objects.count(),
            "binh_luan": BinhLuan.objects.count(),
            "luot_thich": LuotThich.objects.count(),
            "quan_yeu_thich": QuanYeuThich.objects.count(),
            "theo_doi": TheoDoi.objects.count(),
            "bao_cao": BaoCao.objects.count(),
        }

        return Response(
            {
                "thong_bao": "API Măm Măm Food Review đang hoạt động.",
                "so_luong_ban_ghi": du_lieu,
            }
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"thong_bao": "Đã thiết lập CSRF cookie."})


class DangNhapView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = DangNhapSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        django_login(request, user)

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "nguoi_dung": NguoiDungSerializer(
                    user, context={"request": request}
                ).data,
            }
        )


class DangKyView(generics.CreateAPIView):

    serializer_class = DangKySerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        django_login(request, user)

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "nguoi_dung": NguoiDungSerializer(
                    user, context={"request": request}
                ).data,
            },
            status=201,
        )


class DangXuatView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):
        if isinstance(request.auth, Token):
            request.auth.delete()

        django_logout(request)

        return Response({"thong_bao": "Đăng xuất thành công."})


class HoSoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            NguoiDungSerializer(request.user, context={"request": request}).data
        )

    def patch(self, request):
        serializer = NguoiDungSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)
