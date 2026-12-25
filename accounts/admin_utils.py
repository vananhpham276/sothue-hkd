from django.contrib import admin


class ChiXem:
    """Dữ liệu nghiệp vụ chỉ được xem trong trang quản trị.

    Sửa ở đây sẽ bỏ qua kiểm tra kỳ đã chốt và nhật ký (NFR04), đồng thời quản trị viên
    không xử lý nghĩa vụ thuế của hộ (Bảng 2.2).
    """

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ChiXemAdmin(ChiXem, admin.ModelAdmin):
    pass


class ChiXemInline(ChiXem, admin.TabularInline):
    extra = 0
