// Test IDs for the home / landing feature. Naming follows the directive
// in ./auth.js (keys camelCase, values kebab-case `<feature>-<element>`).

export const HOME = {
	// The two ways in, on the landing page. Both land on /access, which spends an emailed
	// one-time link; the shop link re-sends the page address a shop already holds.
	signInShop: 'home-signin-shop',
	signInDesk: 'home-signin-desk',
	signInRegion: 'home-signin',
};
