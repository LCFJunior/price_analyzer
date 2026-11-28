from dataclasses import dataclass


@dataclass
class Product:
    id: str

    marketplace: str

    title: str

    price: float | None

    old_price: float | None

    discount: str | None

    installments: str | None

    seller: str | None

    official_store: bool

    full: bool

    shipping: str | None

    link: str

    image_url: str | None = None

    # ==========================================================
    # ORIGEM DO ANÚNCIO
    # ==========================================================

    # True quando o marketplace indica que o produto
    # é uma compra internacional/importada.
    international: bool = False

    # Cupom só é aplicado ao preço de análise quando sua validade
    # foi confirmada pelo coletor ou por uma etapa de validação.
    coupon_discount: float = 0.0
    coupon_code: str | None = None
    coupon_valid: bool | None = None
    coupon_source: str | None = None
    coupon_offer_price: float | None = None
    payment_discount: float = 0.0
    shipping_cost: float = 0.0
