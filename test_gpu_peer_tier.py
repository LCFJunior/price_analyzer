from analyzers.peer_price_analyzer import (
    PeerPriceAnalyzer,
)

from entities.product import Product
from entities.product_profile import (
    ProductProfile,
)


def create_product(
    *,
    product_id: str,
    title: str,
    price: float,
    seller: str,
) -> Product:
    return Product(
        id=product_id,
        marketplace="Mercado Livre",
        title=title,
        price=price,
        old_price=None,
        discount=None,
        installments=None,
        seller=seller,
        official_store=False,
        full=False,
        shipping="Frete grátis",
        link=(
            f"https://teste.com/"
            f"{product_id}"
        ),
        image_url=None,
        international=False,
    )


def create_gpu_profile(
    *,
    product_id: str,
    brand: str | None,
    model: str,
    memory_gb: int,
    broad_key: str,
    tier_key: str,
    strict_key: str | None,
    variant: str | None,
    gpu_vendor: str,
) -> ProductProfile:
    return ProductProfile(
        product_id=product_id,
        brand=brand,
        model=model,
        memory_gb=memory_gb,
        variant=variant,
        broad_key=broad_key,
        tier_key=tier_key,
        strict_key=strict_key,
        category="gpu",
        attributes={
            "gpu_vendor": gpu_vendor,
            "vram_gb": memory_gb,
            "variant": variant,
            "identity_confidence": (
                "alta"
                if strict_key is not None
                else "media"
            ),
        },
    )


def print_statistics(
    *,
    product: Product,
    statistics,
) -> None:
    print(
        "\n"
        + "=" * 80
    )

    print(
        f"Produto: {product.title}"
    )

    if statistics is None:
        print(
            "Nenhuma referência encontrada."
        )
        return

    print(
        "Escopo: "
        f"{statistics.comparison_scope}"
    )

    print(
        "Chave: "
        f"{statistics.comparison_key}"
    )

    print(
        "Observações: "
        f"{statistics.observations}"
    )

    print(
        "Mediana: "
        f"R$ {statistics.median_price:.2f}"
    )

    print(
        "Média: "
        f"R$ {statistics.average_price:.2f}"
    )

    print(
        "Menor: "
        f"R$ {statistics.minimum_price:.2f}"
    )

    print(
        "Maior: "
        f"R$ {statistics.maximum_price:.2f}"
    )


def main() -> None:
    products = [
        # ======================================================
        # RTX 5060 8GB
        # ======================================================

        create_product(
            product_id="VENTUS001",
            title=(
                "MSI RTX 5060 "
                "Ventus 2X 8GB"
            ),
            price=2499.0,
            seller="Loja A",
        ),

        create_product(
            product_id="VENTUS002",
            title=(
                "MSI RTX 5060 "
                "Ventus 2X 8GB"
            ),
            price=2599.0,
            seller="Loja B",
        ),

        create_product(
            product_id="VENTUS003",
            title=(
                "MSI RTX 5060 "
                "Ventus 2X OC 8GB"
            ),
            price=2450.0,
            seller="Loja A",
        ),

        create_product(
            product_id="SHADOW001",
            title=(
                "MSI RTX 5060 "
                "Shadow 2X 8GB"
            ),
            price=2399.0,
            seller="Loja C",
        ),

        create_product(
            product_id="TRIO001",
            title=(
                "MSI RTX 5060 "
                "Gaming Trio 8GB"
            ),
            price=3299.0,
            seller="Loja D",
        ),

        create_product(
            product_id="EAGLE001",
            title=(
                "Gigabyte RTX 5060 "
                "Eagle OC 8GB"
            ),
            price=2449.0,
            seller="Loja E",
        ),

        create_product(
            product_id="PNY001",
            title=(
                "PNY RTX 5060 "
                "Dual Fan 8GB"
            ),
            price=2429.0,
            seller="Loja F",
        ),

        # ======================================================
        # RTX 5060 TI
        # ======================================================

        create_product(
            product_id="5060TI001",
            title=(
                "MSI RTX 5060 Ti "
                "Ventus 2X 8GB"
            ),
            price=3099.0,
            seller="Loja G",
        ),

        create_product(
            product_id="5060TI002",
            title=(
                "Gigabyte RTX 5060 Ti "
                "Eagle 8GB"
            ),
            price=3199.0,
            seller="Loja H",
        ),

        # ======================================================
        # RTX 5050 8GB
        # ======================================================

        create_product(
            product_id="5050A",
            title=(
                "MSI RTX 5050 "
                "Shadow 2X 8GB"
            ),
            price=1899.0,
            seller="Loja I",
        ),

        create_product(
            product_id="5050B",
            title=(
                "Gigabyte RTX 5050 "
                "Windforce 8GB"
            ),
            price=1999.0,
            seller="Loja J",
        ),

        create_product(
            product_id="5050C",
            title=(
                "PNY RTX 5050 "
                "Dual Fan 8GB"
            ),
            price=1949.0,
            seller="Loja K",
        ),

        # ======================================================
        # RX 9060 XT 16GB
        # ======================================================

        create_product(
            product_id="9060XTA",
            title=(
                "ASRock RX 9060 XT "
                "16GB"
            ),
            price=3399.0,
            seller="Loja L",
        ),

        create_product(
            product_id="9060XTB",
            title=(
                "Sapphire RX 9060 XT "
                "16GB"
            ),
            price=3499.0,
            seller="Loja M",
        ),

        create_product(
            product_id="9060XTC",
            title=(
                "PowerColor RX 9060 XT "
                "16GB"
            ),
            price=3449.0,
            seller="Loja N",
        ),

        # ======================================================
        # GTX 750 TI 4GB
        # ======================================================

        create_product(
            product_id="750TIA",
            title=(
                "Aitek GTX 750 Ti "
                "4GB"
            ),
            price=499.0,
            seller="Loja O",
        ),

        create_product(
            product_id="750TIB",
            title=(
                "Revenger GTX 750 Ti "
                "4GB"
            ),
            price=549.0,
            seller="Loja P",
        ),

        create_product(
            product_id="750TIC",
            title=(
                "Generic GTX 750 Ti "
                "4GB"
            ),
            price=529.0,
            seller="Loja Q",
        ),

        # ======================================================
        # GTX 550 TI 4GB
        # ======================================================

        create_product(
            product_id="550TIA",
            title=(
                "GTX 550 Ti 4GB"
            ),
            price=299.0,
            seller="Loja R",
        ),

        create_product(
            product_id="550TIB",
            title=(
                "GTX 550 Ti 4GB"
            ),
            price=319.0,
            seller="Loja S",
        ),

        # ======================================================
        # GT 610 2GB
        # ======================================================

        create_product(
            product_id="GT610A",
            title=(
                "Evolut GT 610 "
                "2GB"
            ),
            price=169.0,
            seller="Loja T",
        ),

        create_product(
            product_id="GT610B",
            title=(
                "GT 610 2GB"
            ),
            price=179.0,
            seller="Loja U",
        ),

        create_product(
            product_id="GT610C",
            title=(
                "GT 610 2GB"
            ),
            price=189.0,
            seller="Loja V",
        ),

        # ======================================================
        # GT 705 2GB
        #
        # Serve para garantir que GT 610 não mistura com GT 705.
        # ======================================================

        create_product(
            product_id="GT705A",
            title=(
                "Revenger GT 705 "
                "2GB"
            ),
            price=259.0,
            seller="Loja W",
        ),

        create_product(
            product_id="GT705B",
            title=(
                "GT 705 2GB"
            ),
            price=269.0,
            seller="Loja X",
        ),
    ]

    profiles = {
        # ======================================================
        # RTX 5060
        # ======================================================

        "VENTUS001": create_gpu_profile(
            product_id="VENTUS001",
            brand="MSI",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_"
                "ventus_2x_8gb"
            ),
            variant="ventus 2x",
            gpu_vendor="NVIDIA",
        ),

        "VENTUS002": create_gpu_profile(
            product_id="VENTUS002",
            brand="MSI",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_"
                "ventus_2x_8gb"
            ),
            variant="ventus 2x",
            gpu_vendor="NVIDIA",
        ),

        "VENTUS003": create_gpu_profile(
            product_id="VENTUS003",
            brand="MSI",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_"
                "ventus_2x_8gb"
            ),
            variant="ventus 2x",
            gpu_vendor="NVIDIA",
        ),

        "SHADOW001": create_gpu_profile(
            product_id="SHADOW001",
            brand="MSI",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_"
                "shadow_2x_8gb"
            ),
            variant="shadow 2x",
            gpu_vendor="NVIDIA",
        ),

        "TRIO001": create_gpu_profile(
            product_id="TRIO001",
            brand="MSI",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_"
                "gaming_trio_8gb"
            ),
            variant="gaming trio",
            gpu_vendor="NVIDIA",
        ),

        "EAGLE001": create_gpu_profile(
            product_id="EAGLE001",
            brand="GIGABYTE",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "gigabyte_rtx_5060_"
                "eagle_oc_8gb"
            ),
            variant="eagle oc",
            gpu_vendor="NVIDIA",
        ),

        "PNY001": create_gpu_profile(
            product_id="PNY001",
            brand="PNY",
            model="RTX 5060",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_8gb"
            ),
            strict_key=(
                "pny_rtx_5060_"
                "dual_fan_8gb"
            ),
            variant="dual fan",
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # RTX 5060 TI
        # ======================================================

        "5060TI001": create_gpu_profile(
            product_id="5060TI001",
            brand="MSI",
            model="RTX 5060 Ti",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_ti_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_ti_8gb"
            ),
            strict_key=(
                "msi_rtx_5060_ti_"
                "ventus_2x_8gb"
            ),
            variant="ventus 2x",
            gpu_vendor="NVIDIA",
        ),

        "5060TI002": create_gpu_profile(
            product_id="5060TI002",
            brand="GIGABYTE",
            model="RTX 5060 Ti",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_60_ti_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5060_ti_8gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # RTX 5050
        # ======================================================

        "5050A": create_gpu_profile(
            product_id="5050A",
            brand="MSI",
            model="RTX 5050",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_50_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5050_8gb"
            ),
            strict_key=(
                "msi_rtx_5050_"
                "shadow_2x_8gb"
            ),
            variant="shadow 2x",
            gpu_vendor="NVIDIA",
        ),

        "5050B": create_gpu_profile(
            product_id="5050B",
            brand="GIGABYTE",
            model="RTX 5050",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_50_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5050_8gb"
            ),
            strict_key=(
                "gigabyte_rtx_5050_"
                "windforce_8gb"
            ),
            variant="windforce",
            gpu_vendor="NVIDIA",
        ),

        "5050C": create_gpu_profile(
            product_id="5050C",
            brand="PNY",
            model="RTX 5050",
            memory_gb=8,
            broad_key=(
                "gpu_nvidia_"
                "50_50_standard_8gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "rtx_5050_8gb"
            ),
            strict_key=(
                "pny_rtx_5050_"
                "dual_fan_8gb"
            ),
            variant="dual fan",
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # RX 9060 XT
        # ======================================================

        "9060XTA": create_gpu_profile(
            product_id="9060XTA",
            brand="ASROCK",
            model="RX 9060 XT",
            memory_gb=16,
            broad_key=(
                "gpu_amd_"
                "9000_60_xt_16gb"
            ),
            tier_key=(
                "gpu_amd_"
                "rx_9060_xt_16gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="AMD",
        ),

        "9060XTB": create_gpu_profile(
            product_id="9060XTB",
            brand="SAPPHIRE",
            model="RX 9060 XT",
            memory_gb=16,
            broad_key=(
                "gpu_amd_"
                "9000_60_xt_16gb"
            ),
            tier_key=(
                "gpu_amd_"
                "rx_9060_xt_16gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="AMD",
        ),

        "9060XTC": create_gpu_profile(
            product_id="9060XTC",
            brand="POWERCOLOR",
            model="RX 9060 XT",
            memory_gb=16,
            broad_key=(
                "gpu_amd_"
                "9000_60_xt_16gb"
            ),
            tier_key=(
                "gpu_amd_"
                "rx_9060_xt_16gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="AMD",
        ),

        # ======================================================
        # GTX 750 TI
        # ======================================================

        "750TIA": create_gpu_profile(
            product_id="750TIA",
            brand="AITEK",
            model="GTX 750 Ti",
            memory_gb=4,
            broad_key=(
                "gpu_nvidia_"
                "700_50_ti_4gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gtx_750_ti_4gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "750TIB": create_gpu_profile(
            product_id="750TIB",
            brand="REVENGER",
            model="GTX 750 Ti",
            memory_gb=4,
            broad_key=(
                "gpu_nvidia_"
                "700_50_ti_4gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gtx_750_ti_4gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "750TIC": create_gpu_profile(
            product_id="750TIC",
            brand=None,
            model="GTX 750 Ti",
            memory_gb=4,
            broad_key=(
                "gpu_nvidia_"
                "700_50_ti_4gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gtx_750_ti_4gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # GTX 550 TI
        # ======================================================

        "550TIA": create_gpu_profile(
            product_id="550TIA",
            brand=None,
            model="GTX 550 Ti",
            memory_gb=4,
            broad_key=(
                "gpu_nvidia_"
                "500_50_ti_4gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gtx_550_ti_4gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "550TIB": create_gpu_profile(
            product_id="550TIB",
            brand=None,
            model="GTX 550 Ti",
            memory_gb=4,
            broad_key=(
                "gpu_nvidia_"
                "500_50_ti_4gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gtx_550_ti_4gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # GT 610
        # ======================================================

        "GT610A": create_gpu_profile(
            product_id="GT610A",
            brand="EVOLUT",
            model="GT 610",
            memory_gb=2,
            broad_key=(
                "gpu_nvidia_"
                "600_10_standard_2gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gt_610_2gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "GT610B": create_gpu_profile(
            product_id="GT610B",
            brand=None,
            model="GT 610",
            memory_gb=2,
            broad_key=(
                "gpu_nvidia_"
                "600_10_standard_2gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gt_610_2gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "GT610C": create_gpu_profile(
            product_id="GT610C",
            brand=None,
            model="GT 610",
            memory_gb=2,
            broad_key=(
                "gpu_nvidia_"
                "600_10_standard_2gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gt_610_2gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        # ======================================================
        # GT 705
        # ======================================================

        "GT705A": create_gpu_profile(
            product_id="GT705A",
            brand="REVENGER",
            model="GT 705",
            memory_gb=2,
            broad_key=(
                "gpu_nvidia_"
                "700_05_standard_2gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gt_705_2gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),

        "GT705B": create_gpu_profile(
            product_id="GT705B",
            brand=None,
            model="GT 705",
            memory_gb=2,
            broad_key=(
                "gpu_nvidia_"
                "700_05_standard_2gb"
            ),
            tier_key=(
                "gpu_nvidia_"
                "gt_705_2gb"
            ),
            strict_key=None,
            variant=None,
            gpu_vendor="NVIDIA",
        ),
    }

    analyzer = PeerPriceAnalyzer(
        minimum_strict_peers=1,
        minimum_tier_peers=2,
        minimum_broad_peers=4,
    )

    # ==========================================================
    # RTX 5060 VENTUS -> STRICT
    # ==========================================================

    ventus_statistics = (
        analyzer.get_product_statistics(
            product=products[0],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[0],
        statistics=ventus_statistics,
    )

    # ==========================================================
    # RTX 5060 SHADOW -> TIER
    # ==========================================================

    shadow_statistics = (
        analyzer.get_product_statistics(
            product=products[3],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[3],
        statistics=shadow_statistics,
    )

    # ==========================================================
    # RTX 5060 TI
    # ==========================================================

    ti_statistics = (
        analyzer.get_product_statistics(
            product=products[7],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[7],
        statistics=ti_statistics,
    )

    # ==========================================================
    # RTX 5050
    # ==========================================================

    rtx5050_statistics = (
        analyzer.get_product_statistics(
            product=products[9],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[9],
        statistics=rtx5050_statistics,
    )

    # ==========================================================
    # RX 9060 XT
    # ==========================================================

    rx9060xt_statistics = (
        analyzer.get_product_statistics(
            product=products[12],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[12],
        statistics=rx9060xt_statistics,
    )

    # ==========================================================
    # GTX 750 TI
    # ==========================================================

    gtx750ti_statistics = (
        analyzer.get_product_statistics(
            product=products[15],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[15],
        statistics=gtx750ti_statistics,
    )

    # ==========================================================
    # GTX 550 TI
    #
    # Apenas 1 peer.
    # Não deve gerar referência.
    # ==========================================================

    gtx550ti_statistics = (
        analyzer.get_product_statistics(
            product=products[18],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[18],
        statistics=gtx550ti_statistics,
    )

    # ==========================================================
    # GT 610
    # ==========================================================

    gt610_statistics = (
        analyzer.get_product_statistics(
            product=products[20],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[20],
        statistics=gt610_statistics,
    )

    # ==========================================================
    # GT 705
    #
    # Apenas 1 peer.
    # Não deve gerar referência.
    # ==========================================================

    gt705_statistics = (
        analyzer.get_product_statistics(
            product=products[23],
            products=products,
            profiles=profiles,
        )
    )

    print_statistics(
        product=products[23],
        statistics=gt705_statistics,
    )

    # ==========================================================
    # VERIFICAÇÕES
    # ==========================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "VERIFICAÇÕES AUTOMÁTICAS"
    )

    print(
        "=" * 80
    )

    # ======================================================
    # RTX 5060
    # ======================================================

    assert (
        ventus_statistics
        is not None
    )

    assert (
        ventus_statistics
        .comparison_scope
        == "modelo_exato_nacional"
    )

    assert (
        ventus_statistics
        .comparison_key
        == (
            "msi_rtx_5060_"
            "ventus_2x_8gb"
        )
    )

    assert (
        shadow_statistics
        is not None
    )

    assert (
        shadow_statistics
        .comparison_scope
        == "mesmo_tier_nacional"
    )

    assert (
        shadow_statistics
        .comparison_key
        == (
            "gpu_nvidia_"
            "rtx_5060_8gb"
        )
    )

    # ======================================================
    # RTX 5060 TI
    #
    # Só existe 1 peer, então não deve usar
    # RTX 5060 nem RTX 5050 como fallback.
    # ======================================================

    assert (
        ti_statistics
        is None
    )

    # ======================================================
    # RTX 5050
    # ======================================================

    assert (
        rtx5050_statistics
        is not None
    )

    assert (
        rtx5050_statistics
        .comparison_scope
        == "mesmo_tier_nacional"
    )

    assert (
        rtx5050_statistics
        .comparison_key
        == (
            "gpu_nvidia_"
            "rtx_5050_8gb"
        )
    )

    assert (
        rtx5050_statistics.observations
        == 2
    )

    assert (
        rtx5050_statistics.minimum_price
        == 1949.0
    )

    assert (
        rtx5050_statistics.maximum_price
        == 1999.0
    )

    # O preço das RTX 5060 está acima de R$ 2.300.
    # Portanto, se aparecer algo acima disso,
    # algum grupo foi misturado.
    assert (
        rtx5050_statistics.maximum_price
        < 2100.0
    )

    # ======================================================
    # RX 9060 XT
    # ======================================================

    assert (
        rx9060xt_statistics
        is not None
    )

    assert (
        rx9060xt_statistics
        .comparison_scope
        == "mesmo_tier_nacional"
    )

    assert (
        rx9060xt_statistics
        .comparison_key
        == (
            "gpu_amd_"
            "rx_9060_xt_16gb"
        )
    )

    assert (
        rx9060xt_statistics.observations
        == 2
    )

    assert (
        rx9060xt_statistics.minimum_price
        == 3449.0
    )

    assert (
        rx9060xt_statistics.maximum_price
        == 3499.0
    )

    # ======================================================
    # GTX 750 TI
    # ======================================================

    assert (
        gtx750ti_statistics
        is not None
    )

    assert (
        gtx750ti_statistics
        .comparison_scope
        == "mesmo_tier_nacional"
    )

    assert (
        gtx750ti_statistics
        .comparison_key
        == (
            "gpu_nvidia_"
            "gtx_750_ti_4gb"
        )
    )

    assert (
        gtx750ti_statistics.observations
        == 2
    )

    assert (
        gtx750ti_statistics.minimum_price
        == 529.0
    )

    assert (
        gtx750ti_statistics.maximum_price
        == 549.0
    )

    # GT 610 custa ~R$ 180.
    # GTX 550 Ti custa ~R$ 300.
    # Nenhuma delas pode contaminar GTX 750 Ti.
    assert (
        gtx750ti_statistics.minimum_price
        > 400.0
    )

    # ======================================================
    # GTX 550 TI
    #
    # Só 1 peer.
    # Não pode usar GTX 750 Ti como fallback.
    # ======================================================

    assert (
        gtx550ti_statistics
        is None
    )

    # ======================================================
    # GT 610
    # ======================================================

    assert (
        gt610_statistics
        is not None
    )

    assert (
        gt610_statistics
        .comparison_scope
        == "mesmo_tier_nacional"
    )

    assert (
        gt610_statistics
        .comparison_key
        == (
            "gpu_nvidia_"
            "gt_610_2gb"
        )
    )

    assert (
        gt610_statistics.observations
        == 2
    )

    assert (
        gt610_statistics.minimum_price
        == 179.0
    )

    assert (
        gt610_statistics.maximum_price
        == 189.0
    )

    # GT 705 custa ~R$ 260.
    # Não pode entrar no TIER da GT 610.
    assert (
        gt610_statistics.maximum_price
        < 200.0
    )

    # ======================================================
    # GT 705
    #
    # Só 1 peer.
    # GT 610 não pode completar o mínimo.
    # ======================================================

    assert (
        gt705_statistics
        is None
    )

    # ======================================================
    # ISOLAMENTO DAS CHAVES
    # ======================================================

    assert (
        profiles["5050A"].tier_key
        != profiles["VENTUS001"].tier_key
    )

    assert (
        profiles["5050A"].tier_key
        != profiles["5060TI001"].tier_key
    )

    assert (
        profiles["5050A"].broad_key
        != profiles["VENTUS001"].broad_key
    )

    assert (
        profiles["9060XTA"].tier_key
        != profiles["5050A"].tier_key
    )

    assert (
        profiles["750TIA"].tier_key
        != profiles["550TIA"].tier_key
    )

    assert (
        profiles["750TIA"].broad_key
        != profiles["550TIA"].broad_key
    )

    assert (
        profiles["GT610A"].tier_key
        != profiles["GT705A"].tier_key
    )

    assert (
        profiles["GT610A"].broad_key
        != profiles["GT705A"].broad_key
    )

    # ======================================================
    # RESULTADO
    # ======================================================

    print(
        "✓ RTX 5060 Ventus continua usando STRICT"
    )

    print(
        "✓ RTX 5060 Shadow continua usando TIER"
    )

    print(
        "✓ RTX 5060 Ti não mistura com RTX 5060"
    )

    print(
        "✓ RTX 5050 usa apenas RTX 5050 no TIER"
    )

    print(
        "✓ RTX 5050 não mistura com RTX 5060"
    )

    print(
        "✓ RX 9060 XT usa apenas RX 9060 XT"
    )

    print(
        "✓ AMD não mistura com NVIDIA"
    )

    print(
        "✓ GTX 750 Ti usa apenas GTX 750 Ti"
    )

    print(
        "✓ GTX 550 Ti não força fallback inseguro"
    )

    print(
        "✓ GT 610 usa apenas GT 610"
    )

    print(
        "✓ GT 705 não usa GT 610 como referência"
    )

    print(
        "✓ Modelos legacy permanecem isolados"
    )

    print(
        "✓ STRICT/TIER/BROAD continuam consistentes"
    )

    print(
        "\nTESTE CONCLUÍDO COM SUCESSO."
    )


if __name__ == "__main__":
    main()