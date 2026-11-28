from entities.effective_price import (
    EffectivePrice,
)
from entities.product import Product


class EffectivePriceService:
    def calculate(
        self,
        *,
        product: Product,
        coupon_discount: float = 0.0,
        payment_discount: float = 0.0,
        shipping_cost: float = 0.0,
        coupon_code: str | None = None,
        coupon_valid: bool | None = None,
        coupon_source: str | None = None,
        coupon_offer_price: float | None = None,
    ) -> EffectivePrice | None:
        if (
            product.price is None
            or product.price <= 0
        ):
            return None

        listed_price = float(
            product.price
        )

        coupon_discount = max(
            0.0,
            coupon_discount,
        )

        if (
            coupon_offer_price is not None
            and 0 < coupon_offer_price < listed_price
        ):
            coupon_discount = max(
                coupon_discount,
                listed_price - coupon_offer_price,
            )
        else:
            coupon_offer_price = None

        payment_discount = max(
            0.0,
            payment_discount,
        )

        shipping_cost = max(
            0.0,
            shipping_cost,
        )

        # Um cupom não confirmado não deve
        # alterar o preço efetivamente usado
        # pelo analisador.
        applied_coupon_discount = 0.0

        if coupon_valid is True:
            applied_coupon_discount = (
                coupon_discount
            )

        subtotal = (
            listed_price
            - applied_coupon_discount
            - payment_discount
        )

        subtotal = max(
            0.0,
            subtotal,
        )

        final_price = (
            subtotal
            + shipping_cost
        )

        return EffectivePrice(
            listed_price=round(
                listed_price,
                2,
            ),
            final_price=round(
                final_price,
                2,
            ),
            coupon_discount=round(
                applied_coupon_discount,
                2,
            ),
            payment_discount=round(
                payment_discount,
                2,
            ),
            shipping_cost=round(
                shipping_cost,
                2,
            ),
            coupon_code=coupon_code,
            coupon_valid=coupon_valid,
            coupon_source=coupon_source,
            coupon_offer_discount=round(
                coupon_discount,
                2,
            ),
            coupon_offer_price=(
                round(coupon_offer_price, 2)
                if coupon_offer_price is not None
                else (
                    round(listed_price - coupon_discount, 2)
                    if coupon_discount > 0
                    else None
                )
            ),
        )
