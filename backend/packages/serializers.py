from rest_framework import serializers

from .models import Package, PackageDependency


class PackageSerializer(serializers.ModelSerializer):
    vulnerability_count = serializers.IntegerField(help_text='모든 버전을 통틀어 등록된 취약점 수(별칭은 하나로 셈)')

    class Meta:
        model = Package
        fields = [
            'name', 'normalized_name', 'summary', 'latest_version', 'latest_released_at', 'download_rank',
            'osv_status', 'vulnerability_count',
        ]


class PackageListSerializer(PackageSerializer):
    """catalog.attach_latest_counts()를 거친 패키지를 받는다."""

    latest_vulnerability_count = serializers.IntegerField(
        allow_null=True, help_text='최신 버전에 해당하는 취약점 수(별칭은 하나로 셈). 확인하지 못했으면 null')
    clean_version = serializers.CharField(
        help_text='최신 버전에 취약점이 있을 때, 알려진 취약점을 찾지 못한 가장 높은 정식 버전. 없으면 빈 문자열')

    class Meta(PackageSerializer.Meta):
        fields = [*PackageSerializer.Meta.fields, 'latest_vulnerability_count', 'clean_version']


class DependencySerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageDependency
        fields = ['name', 'requirement', 'specifier', 'marker']


class PackageDetailSerializer(PackageSerializer):
    """security_status, versions, vulnerabilities는 catalog.describe()의 결과이다."""

    license = serializers.SerializerMethodField()
    project_urls = serializers.SerializerMethodField()

    class Meta(PackageSerializer.Meta):
        fields = [
            *PackageSerializer.Meta.fields, 'requires_python', 'license', 'license_status', 'project_urls',
            'osv_checked_at', 'collected_at',
        ]

    def get_license(self, package):
        # 원문 전체를 넣은 패키지가 있어 한 줄짜리 이름만 보여준다.
        text = package.license_expression or package.license_text.strip()
        return text if len(text) <= 100 and '\n' not in text else ''

    def get_project_urls(self, package):
        # 외부에서 온 값이라 javascript: 같은 주소를 링크로 내보내지 않는다.
        return {
            label: url for label, url in package.project_urls.items()
            if isinstance(url, str) and url.lower().startswith(('https://', 'http://'))
        }
