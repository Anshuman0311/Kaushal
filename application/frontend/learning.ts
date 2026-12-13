export const resources:Record<string,string>={
 Python:'https://docs.python.org/3/tutorial/',
 SQL:'https://www.postgresql.org/docs/current/tutorial.html',
 'Power BI':'https://learn.microsoft.com/en-us/training/powerplatform/power-bi/',
 JavaScript:'https://developer.mozilla.org/en-US/docs/Learn_web_development',
 HTML:'https://developer.mozilla.org/en-US/docs/Learn_web_development',
 CSS:'https://developer.mozilla.org/en-US/docs/Learn_web_development',
 Git:'https://git-scm.com/book/en/v2'
}
export const prerequisites:Record<string,string[]>={React:['JavaScript'],TypeScript:['JavaScript'],Django:['Python'],Pandas:['Python'],'Machine learning':['Statistics'],'Deep learning':['Machine learning'],Spring:['Java'],'Spring Boot':['Java'],Kubernetes:['Docker']}
export const practice:Record<string,string>={
 Python:'Read a messy CSV, flag duplicates and write a test for missing values.',
 SQL:'Join orders to customers and reconcile monthly totals against the source records.',
 'Power BI':'Build a regional sales dashboard with filters and validate one figure by hand.',
 Tableau:'Chart a monthly trend and annotate a change that merits investigation.',
 Excel:'Clean transaction dates and build a pivot table with monthly totals.',
 JavaScript:'Build a filterable directory and add a keyboard-accessible reset control.',
 Git:'Create a feature branch, resolve a merge conflict and document the steps.',
 Statistics:'Compare two sample means and explain the uncertainty in the difference.'
}
