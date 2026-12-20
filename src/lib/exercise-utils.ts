export function exerciseVideoSearchUrl(name: string, englishName?: string | null) {
  const query = `${englishName || name} exercise form tutorial`;
  return `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`;
}
