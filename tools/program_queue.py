"""Offline completion planning only. Never launches workers or grants authority."""
import json
from pathlib import Path


def validate(document):
    tasks = document['actions']
    ids = [task['id'] for task in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate action ID')
    indexed = {task['id']: task for task in tasks}
    required = ('owner', 'priority', 'dependencies', 'state', 'acceptance',
                'evidence', 'next_action', 'approval_category')
    for task in tasks:
        if any(key not in task or task[key] in ('', None) for key in required):
            raise ValueError('incomplete action')
        if task['priority'] not in ('P0', 'P1', 'P2', 'P3'):
            raise ValueError('invalid priority')
        if task['state'] not in ('READY_OFFLINE', 'BLOCKED_EVIDENCE',
                                  'BLOCKED_APPROVAL', 'QUEUED', 'COMPLETE'):
            raise ValueError('invalid state')
        if task['state'] == 'COMPLETE' and not task['evidence']:
            raise ValueError('completion without evidence')
        if task['project'] == 'DATI' and task['state'] != 'QUEUED':
            raise ValueError('DATI remains queued')
        if any(dep not in indexed for dep in task['dependencies']):
            raise ValueError('unknown dependency')
    visiting, visited = set(), set()

    def visit(key):
        if key in visiting:
            raise ValueError('dependency cycle')
        if key in visited:
            return
        visiting.add(key)
        for dep in indexed[key]['dependencies']:
            visit(dep)
        visiting.remove(key)
        visited.add(key)
    for key in indexed:
        visit(key)
    # This graph only plans engineering. Advisory historical profitability
    # cannot become an execution-engineering prerequisite by a transitive edge.
    def ancestors(key):
        result = set(indexed[key]['dependencies'])
        for dep in indexed[key]['dependencies']:
            result.update(ancestors(dep))
        return result
    for key, task in indexed.items():
        if task.get('lane') == 'execution_engineering':
            if any(indexed[dep].get('lane') == 'historical_profitability'
                   for dep in ancestors(key)):
                raise ValueError('advisory research cannot gate execution engineering')
    return indexed


def ready_offline(document):
    indexed = validate(document)
    return sorted((key for key, task in indexed.items()
                   if task['state'] == 'READY_OFFLINE'
                   and task['approval_category'] == 'EXISTING_OFFLINE'
                   and all(indexed[dep]['state'] == 'COMPLETE'
                           for dep in task['dependencies'])),
                  key=lambda key: (indexed[key]['priority'], key))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('registry', type=Path)
    args = parser.parse_args()
    doc = json.loads(args.registry.read_text(encoding='utf-8'))
    indexed = validate(doc)
    print(json.dumps({'valid': True, 'enumerated_actions': len(indexed),
                      'ready_offline': ready_offline(doc),
                      'dispatch_enabled': False}, indent=2))
