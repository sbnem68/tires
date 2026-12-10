import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { OfferCard as DriverCard } from "@/components/site/OffersResults";
import { previewOffer } from "@/components/shop/ShopSlots";

/**
 * The shop's preview is the driver's card (AG-0116), and the driver's card names the area, not the
 * shop (AG-0122). These two tests hold the two halves together: if either drifts, the shop is
 * checking a card no driver will ever see.
 */

const shop = { name: "Bayfront Tire and Auto", city: "Hamilton", subarea: "East Hamilton" };

const renderCard = async (offer) => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => { root.render(<DriverCard offer={offer} index={0} />); });
  return container;
};

const offer = () => previewOffer({
  packageType: "set_of_4", size: "225/65R17", brand: "Goodyear", brandTier: "well_known",
  condition: "new", cents: 98000, shop,
});

test("the preview says where, so it carries the shop's subarea and never its name", () => {
  const preview = offer();
  expect(preview.shop_area).toBe("East Hamilton");
  // Kept for the desk screens that read the same object; the card below never prints it.
  expect(preview.shop_name).toBe("Bayfront Tire and Auto");
});

test("a shop with no subarea previews with its city, and the card prints no name", async () => {
  const preview = previewOffer({
    packageType: "pair", size: "215/65R16", brand: "Kumho", brandTier: "value",
    condition: "used", cents: 39000, shop: { name: "Bayfront Tire and Auto", city: "Hamilton" },
  });
  expect(preview.shop_area).toBe("Hamilton");

  const container = await renderCard(preview);
  expect(container.querySelector('[data-testid="offer-shop"]').textContent).toBe("Partner shop in Hamilton");
  expect(container.textContent).not.toContain("Bayfront Tire and Auto");
});
