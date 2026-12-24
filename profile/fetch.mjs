import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..');
const CONFIG_PATH = resolve(__dirname, 'config.json');
const OUT_PATH = resolve(__dirname, 'data', 'github.json');
const GRAPHQL_URL = 'https://api.github.com/graphql';

async function graphql(token, username, query, variables = {}) {
  const res = await fetch(GRAPHQL_URL, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
      'User-Agent': `${username}-profile-cards`,
    },
    body: JSON.stringify({ query, variables }),
  });

  if (!res.ok) {
    const body = await res.text();
    throw new Error(`GitHub GraphQL HTTP ${res.status}: ${body.slice(0, 400)}`);
  }

  const json = await res.json();
  if (json.errors?.length) {
    const msg = json.errors.map((e) => e.message).join('; ');
    throw new Error(`GitHub GraphQL error: ${msg}`);
  }
  return json.data;
}

const MAIN_QUERY = `
  query ProfileData($login: String!, $cursor: String) {
    user(login: $login) {
      login
      createdAt
      followers {
        totalCount
      }
      pullRequests {
        totalCount
      }
      issues {
        totalCount
      }
      repositories(
        privacy: PUBLIC
        isFork: false
        ownerAffiliations: OWNER
        first: 100
        after: $cursor
        orderBy: { field: UPDATED_AT, direction: DESC }
      ) {
        totalCount
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          name
          stargazerCount
          languages(first: 20, orderBy: { field: SIZE, direction: DESC }) {
            edges {
              size
              node {
                name
                color
              }
            }
          }
        }
      }
      contributionsCollection {
        totalCommitContributions
        totalPullRequestContributions
        totalIssueContributions
        totalRepositoryContributions
        restrictedContributionsCount
        contributionCalendar {
          totalContributions
          weeks {
            contributionDays {
              date
              contributionCount
              contributionLevel
            }
          }
        }
      }
    }
  }
`;

const REPOS_PAGE_QUERY = `
  query MoreRepos($login: String!, $cursor: String!) {
    user(login: $login) {
      repositories(
        privacy: PUBLIC
        isFork: false
        ownerAffiliations: OWNER
        first: 100
        after: $cursor
        orderBy: { field: UPDATED_AT, direction: DESC }
      ) {
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          name
          stargazerCount
          languages(first: 20, orderBy: { field: SIZE, direction: DESC }) {
            edges {
              size
              node {
                name
                color
              }
            }
          }
        }
      }
    }
  }
`;

const LEVEL_MAP = {
  NONE: 0,
  FIRST_QUARTILE: 1,
  SECOND_QUARTILE: 2,
  THIRD_QUARTILE: 3,
  FOURTH_QUARTILE: 4,
};

async function fetchLifetimeCommits(token, username, createdAt, now) {
  const startYear = Math.max(
    new Date(createdAt).getUTCFullYear(),
    now.getUTCFullYear() - 14,
  );
  const endYear = now.getUTCFullYear();
  const fields = [];
  for (let year = startYear; year <= endYear; year++) {
    const from = `${year}-01-01T00:00:00Z`;
    const to =
      year === endYear ? now.toISOString() : `${year}-12-31T23:59:59Z`;
    fields.push(
      `y${year}: contributionsCollection(from: "${from}", to: "${to}") { totalCommitContributions }`,
    );
  }
  const query = `query LifetimeCommits($login: String!) { user(login: $login) { ${fields.join('\n')} } }`;
  const data = await graphql(token, username, query, { login: username });
  let total = 0;
  for (const year of Object.keys(data.user || {})) {
    total += data.user[year]?.totalCommitContributions || 0;
  }
  return total;
}

async function main() {
  const token = process.env.GITHUB_TOKEN?.trim();
  if (!token) {
    console.log(
      'GITHUB_TOKEN is not set — skipping GitHub API fetch (no error). render.mjs will use sample data if profile/data/github.json does not exist.',
    );
    return;
  }

  const config = JSON.parse(await readFile(CONFIG_PATH, 'utf8'));
  const username = config.username;
  if (!username) {
    throw new Error('Missing "username" in profile/config.json');
  }

  const now = new Date();
  console.log(`Fetching public GitHub data for @${username}...`);

  const first = await graphql(token, username, MAIN_QUERY, {
    login: username,
    cursor: null,
  });
  const user = first.user;
  if (!user) {
    throw new Error(`GitHub user "${username}" not found.`);
  }

  const allRepoNodes = [...user.repositories.nodes];
  let pageInfo = user.repositories.pageInfo;
  while (pageInfo.hasNextPage) {
    const next = await graphql(token, username, REPOS_PAGE_QUERY, {
      login: username,
      cursor: pageInfo.endCursor,
    });
    allRepoNodes.push(...next.user.repositories.nodes);
    pageInfo = next.user.repositories.pageInfo;
  }

  let stars = 0;
  const langMap = new Map();
  for (const repo of allRepoNodes) {
    if (!repo) continue;
    stars += repo.stargazerCount || 0;
    for (const edge of repo.languages?.edges || []) {
      const name = edge.node?.name;
      const size = edge.size || 0;
      if (!name || size <= 0) continue;
      const prev = langMap.get(name) || {
        name,
        size: 0,
        color: edge.node?.color || null,
      };
      prev.size += size;
      langMap.set(name, prev);
    }
  }

  const languages = [...langMap.values()].sort((a, b) => b.size - a.size);
  const totalLanguageBytes = languages.reduce((sum, l) => sum + l.size, 0);

  let commits = user.contributionsCollection.totalCommitContributions || 0;
  try {
    const lifetime = await fetchLifetimeCommits(
      token,
      username,
      user.createdAt,
      now,
    );
    if (lifetime >= commits) commits = lifetime;
  } catch (err) {
    console.warn(`Could not fetch lifetime commits, using last 12 months: ${err.message}`);
  }

  const calendar = user.contributionsCollection.contributionCalendar;
  const weeks = calendar.weeks.map((week) =>
    week.contributionDays.map((day) => ({
      date: day.date,
      count: day.contributionCount,
      level: LEVEL_MAP[day.contributionLevel] ?? 0,
    })),
  );

  const output = {
    source: 'github-graphql',
    fetchedAt: now.toISOString(),
    username: user.login,
    createdAt: user.createdAt,
    stats: {
      commits,
      commitsLastYear: user.contributionsCollection.totalCommitContributions || 0,
      prs: user.pullRequests.totalCount || 0,
      issues: user.issues.totalCount || 0,
      stars,
      repos: user.repositories.totalCount || 0,
      followers: user.followers.totalCount || 0,
    },
    languages: languages.map((l) => ({
      name: l.name,
      size: l.size,
      color: l.color,
      percent: totalLanguageBytes > 0 ? (l.size / totalLanguageBytes) * 100 : 0,
    })),
    totalLanguageBytes,
    calendar: {
      totalContributions: calendar.totalContributions || 0,
      weeks,
    },
  };

  await mkdir(dirname(OUT_PATH), { recursive: true });
  await writeFile(OUT_PATH, JSON.stringify(output, null, 2) + '\n', 'utf8');
  console.log(
    `Saved ${OUT_PATH.replace(ROOT + '/', '')}: ${output.stats.commits} commits, ${output.stats.prs} PRs, ${output.stats.issues} issues, ${output.stats.stars} stars, ${output.stats.repos} repos, ${output.stats.followers} followers, ${output.calendar.totalContributions} contributions.`,
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
