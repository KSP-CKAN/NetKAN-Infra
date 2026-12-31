import logging
from typing import Optional, List, Dict, Any, Pattern, Union
from github import Github, GithubException
from github.PullRequest import PullRequest
from github.Repository import Repository

from .common import USER_AGENT


class GitHubPR:
    token: str
    git_repo: str
    user: str
    _repo: Repository

    def __init__(self, token: str, repo: str, user: str) -> None:
        self.token = token
        self.git_repo = repo
        self.user = user

    @property
    def repo(self) -> Repository:
        if getattr(self, '_repo', None) is None:
            self._repo = Github(self.token, user_agent=USER_AGENT).get_repo(
                f'{self.user}/{self.git_repo}')
        return self._repo

    @property
    def default_branch(self) -> str:
        return self.repo.default_branch

    def create_pull_request(self, title: str, branch: str, body: str,
                            labels: Optional[List[str]] = None) -> None:
        try:
            pull = self.repo.create_pull(self.default_branch, branch,
                                         title=title, body=body)
            logging.info('Pull request for %s opened at %s',
                         branch, pull.html_url)

            if labels:
                # Labels have to be set separately
                pull.set_labels(*labels)

        except GithubException as exc:
            logging.error('Pull request for %s failed: %s',
                          branch, self.get_error_message(exc.data))
            login = self.repo.owner.login
            logging.info(
                'Attempting to find existing PR via head=%s:%s', login, branch)
            for pull in self.repo.get_pulls(head=f'{login}:{branch}'):
                # Post description as a comment if pull request exists
                logging.info('PR found: #%s %s', pull.number, pull.title)
                comment = pull.create_issue_comment(body)
                logging.info('Comment added with id %s', comment.id)

    def find_pull_request(self, body_pattern: Pattern[str]) -> Optional[PullRequest]:
        try:
            return next((pull for pull in self.repo.get_pulls(state='open')
                         if body_pattern.search(pull.body or '')),
                        None)
        except GithubException as exc:
            logging.error('Failed to search pull requests: %s',
                          self.get_error_message(exc.data))
            return None

    @staticmethod
    def get_error_message(exc_data: Union[str, Dict[str, Any]]) -> str:
        return exc_data if isinstance(exc_data, str) else ' - '.join([
                           exc_data.get('message',
                                        'Unknown error'),
                           *(err['message']
                             for err in exc_data.get('errors', [])
                             if 'message' in err)])
