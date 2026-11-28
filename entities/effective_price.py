from dataclasses import dataclass


@dataclass
class EffectivePrice:
    listed_price: float

    final_price: float

    coupon_discount: float = 0.0

    payment_discount: float = 0.0

    shipping_cost: float = 0.0

    coupon_code: str | None = None

    coupon_valid: bool | None = None

    coupon_source: str | None = None

    coupon_offer_discount: float = 0.0

    coupon_offer_price: float | None = None

    @property
    def total_discount(self) -> float:
        return round(
            self.listed_price
            - self.final_price,
            2,
        )

    @property
    def total_discount_percentage(
        self,
    ) -> float:
        if self.listed_price <= 0:
            return 0.0

        discount = (
            (
                self.listed_price
                - self.final_price
            )
            / self.listed_price
        ) * 100

        return round(
            max(
                0.0,
                discount,
            ),
            2,
        )

    @property
    def has_coupon(self) -> bool:
        return (
            self.coupon_discount > 0
            or self.coupon_offer_discount > 0
            or self.coupon_code is not None
        )

    @property
    def has_confirmed_coupon(
        self,
    ) -> bool:
        return (
            self.has_coupon
            and self.coupon_valid is True
            and self.coupon_discount > 0
        )
