import "@/App.css";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { SiteProvider } from "@/context/SiteContext";
import { captureAttribution } from "@/lib/attribution";
import AccessPage from "@/pages/AccessPage";
import AdminGate from "@/components/admin/AdminGate";
import ErrorBoundary from "@/components/site/ErrorBoundary";
import { ScrollManager } from "@/components/site/ScrollManager";
import AdminAccountsPage from "@/pages/AdminAccountsPage";
import AdminChannelsPage from "@/pages/AdminChannelsPage";
import AdminLeadsPage from "@/pages/AdminLeadsPage";
import AdminMissedDemandPage from "@/pages/AdminMissedDemandPage";
import AdminReferralsPage from "@/pages/AdminReferralsPage";
import AdminLocationsPage from "@/pages/AdminLocationsPage";
import AdminPipelinePage from "@/pages/AdminPipelinePage";
import AdminDeskPage from "@/pages/AdminDeskPage";
import AdminOffersPage from "@/pages/AdminOffersPage";
import AdminProspectsPage from "@/pages/AdminProspectsPage";
import AdminShopsPage from "@/pages/AdminShopsPage";
import AdminShopPage from "@/pages/AdminShopPage";
import AdminSettingsPage from "@/pages/AdminSettingsPage";
import ArchitectureReviewPage from "@/pages/ArchitectureReviewPage";
import CityPage from "@/pages/CityPage";
import ContactPage from "@/pages/ContactPage";
import ForShopsPage from "@/pages/ForShopsPage";
import HomePage from "@/pages/HomePage";
import NotFoundPage from "@/pages/NotFoundPage";
import PrivacyPage from "@/pages/PrivacyPage";
import PublicShopPage from "@/pages/PublicShopPage";
import QuotePage from "@/pages/QuotePage";
import ShopPage from "@/pages/ShopPage";
import ShopQuietPage from "@/pages/ShopQuietPage";
import ShopStartPage from "@/pages/ShopStartPage";
import ShopReplyPage from "@/pages/ShopReplyPage";
import TermsPage from "@/pages/TermsPage";
import TireMatchPage from "@/pages/TireMatchPage";

// Capture the landing URL, referrer and campaign parameters once, before any routing or redirect.
captureAttribution();

function App() {
  return (
    <ErrorBoundary>
    <BrowserRouter>
      <ScrollManager />
      <SiteProvider>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/tire-match" element={<TireMatchPage />} />
          <Route path="/for-shops" element={<ForShopsPage />} />
          <Route path="/privacy" element={<PrivacyPage />} />
          <Route path="/terms" element={<TermsPage />} />
          <Route path="/contact" element={<ContactPage />} />
          {/* Staging-only internal page; its API returns 404 in production. */}
          <Route path="/internal/architecture" element={<ArchitectureReviewPage />} />
          {/* One sign-in for every admin screen: the gate verifies the token before a screen loads. */}
          <Route path="/admin/channels" element={<AdminGate><AdminChannelsPage /></AdminGate>} />
          <Route path="/admin/desk" element={<AdminGate><AdminDeskPage /></AdminGate>} />
          <Route path="/admin/offers" element={<AdminGate><AdminOffersPage /></AdminGate>} />
          <Route path="/admin/pipeline" element={<AdminGate><AdminPipelinePage /></AdminGate>} />
          <Route path="/admin/locations" element={<AdminGate><AdminLocationsPage /></AdminGate>} />
          <Route path="/admin/missed-demand" element={<AdminGate><AdminMissedDemandPage /></AdminGate>} />
          <Route path="/admin/referrals" element={<AdminGate><AdminReferralsPage /></AdminGate>} />
          <Route path="/admin/leads" element={<AdminGate><AdminLeadsPage /></AdminGate>} />
          <Route path="/admin/prospects" element={<AdminGate><AdminProspectsPage /></AdminGate>} />
          <Route path="/admin/shops" element={<AdminGate><AdminShopsPage /></AdminGate>} />
          <Route path="/admin/shops/:shopId" element={<AdminGate><AdminShopPage /></AdminGate>} />
          <Route path="/admin/accounts" element={<AdminGate role="owner"><AdminAccountsPage /></AdminGate>} />
          <Route path="/admin/settings" element={<AdminGate role="owner"><AdminSettingsPage /></AdminGate>} />
          {/* One page that both asks for a way in and spends the link that arrives. Declared before
              /:citySlug for the same reason as everything else here: "access" is not a city. */}
          <Route path="/access" element={<AccessPage />} />
          {/* The driver's quote link. Declared before /:citySlug or the city page would claim "q". */}
          <Route path="/q/:token" element={<QuotePage />} />
          {/* The shop's own private link, same idea and same place in the route order. */}
          <Route path="/shop/:token" element={<ShopPage />} />
          <Route path="/shop/:token/quiet" element={<ShopQuietPage />} />
          <Route path="/shop/:token/start" element={<ShopStartPage />} />
          {/* The shop's reply to an ask, opened from the email. Same credential model, same place. */}
          <Route path="/r/:token" element={<ShopReplyPage />} />
          {/* Intuitive redirects for common guessed URLs so drivers and shops never hit a dead 404 */}
          <Route path="/admin" element={<Navigate to="/admin/desk" replace />} />
          <Route path="/shops" element={<Navigate to="/for-shops" replace />} />
          <Route path="/partners" element={<Navigate to="/for-shops" replace />} />
          <Route path="/list-your-shop" element={<Navigate to="/for-shops" replace />} />
          {/* The rest of the short list docs/SHOP_CONVERSION_AUDIT.md G2 names. A flyer, an ad or a
              partner's page can guess any of these, and each one used to fall through to /:citySlug
              and answer a shop with a city page it never asked for. */}
          <Route path="/join" element={<Navigate to="/for-shops" replace />} />
          <Route path="/join-us" element={<Navigate to="/for-shops" replace />} />
          <Route path="/apply" element={<Navigate to="/for-shops" replace />} />
          <Route path="/onboarding" element={<Navigate to="/for-shops" replace />} />
          <Route path="/signup" element={<Navigate to="/for-shops" replace />} />
          <Route path="/register" element={<Navigate to="/for-shops" replace />} />
          <Route path="/login" element={<Navigate to="/access" replace />} />
          <Route path="/signin" element={<Navigate to="/access" replace />} />
          <Route path="/sign-in" element={<Navigate to="/access" replace />} />
          <Route path="/match" element={<Navigate to="/tire-match" replace />} />
          <Route path="/quote" element={<Navigate to="/tire-match" replace />} />
          <Route path="/quotes" element={<Navigate to="/tire-match" replace />} />
          {/* Indexable public shop showcase and city+size SEO landing pages */}
          <Route path="/:citySlug/shops/:shopSlug" element={<PublicShopPage />} />
          <Route path="/:citySlug/tires/:sizeSlug" element={<CityPage />} />
          <Route path="/:citySlug" element={<CityPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </SiteProvider>
    </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
