'''Duplicate file finder with a small stdlib-only core.'''

from .core import DuplicateGroup, FileEntry, ScanResult, find_duplicates

__all__ = ['DuplicateGroup', 'FileEntry', 'ScanResult', 'find_duplicates']
__version__ = '0.1.0'
