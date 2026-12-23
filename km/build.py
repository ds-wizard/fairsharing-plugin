"""Build the FAIRsharing test knowledge model bundle (metamodel 21).

Run: python3 km/build.py  (writes km/dsw.fairsharing-test_0.1.0.km)
     python3 km/build.py 20 OUT.km  (for a wizard on metamodel 20, e.g. 5.0)
"""

import json
import pathlib
import sys
import uuid

KM_ID = 'dsw.fairsharing-test'
VERSION = '0.1.0'
METAMODEL_VERSION = int(sys.argv[1]) if len(sys.argv) > 1 else 21
PLUGIN_UUID = '2a5df1ea-5100-4fad-8973-672febbb27e6'  # plugin/src/metadata.ts
CREATED_AT = '2026-12-09T00:00:00Z'
NIL = '00000000-0000-0000-0000-000000000000'

KM_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, KM_ID))


def uid(name: str) -> str:
    # stable UUIDs, so rebuilding keeps the paths of existing replies
    return str(uuid.uuid5(uuid.UUID(KM_UUID), name))


events: list[dict] = []


def event(name: str, parent: str, content: dict) -> str:
    entity = KM_UUID if name == 'km' else uid(name)
    events.append({
        'uuid': uid(f'event:{name}'),
        'parentUuid': parent,
        'entityUuid': entity,
        'content': {'annotations': [], **content},
        'createdAt': CREATED_AT,
    })
    return entity


def integration(name: str, title: str, registry: str, mode: str) -> str:
    return event(name, KM_UUID, {
        'eventType': 'AddIntegrationEvent',
        'integrationType': 'PluginIntegration',
        'name': title,
        'pluginUuid': PLUGIN_UUID,
        'pluginIntegrationId': 'fairsharing',
        'pluginIntegrationSettings': {'registry': registry, 'policyMode': mode},
    })


def question(name: str, parent: str, title: str, text: str,
             question_type: str, **extra: object) -> str:
    return event(name, parent, {
        'eventType': 'AddQuestionEvent',
        'questionType': question_type,
        'title': title,
        'text': text,
        'requiredPhaseUuid': None,
        'tagUuids': [],
        # question prefill came with metamodel 21
        **({'prefill': None} if METAMODEL_VERSION >= 21 else {}),
        **extra,
    })


def integration_question(name: str, parent: str, title: str, text: str,
                         integration_uuid: str) -> str:
    return question(name, parent, title, text, 'IntegrationQuestion',
                    integrationUuid=integration_uuid, variables={})


def chapter(name: str, title: str, text: str) -> str:
    return event(name, KM_UUID, {
        'eventType': 'AddChapterEvent', 'title': title, 'text': text,
    })


event('km', NIL, {'eventType': 'AddKnowledgeModelEvent'})

policies = integration('int:policies', 'FAIRsharing policies', 'policy', 'none')
standards_all = integration(
    'int:standards-all', 'FAIRsharing standards', 'standard', 'none')
standards = integration(
    'int:standards', 'FAIRsharing standards (policies first)',
    'standard', 'boost')
databases = integration(
    'int:databases', 'FAIRsharing databases (policies only)',
    'database', 'only')

ch = chapter('ch:policies', 'Policies',
             'The policies that apply to the project.')
lst = question('q:policies', ch, 'Applicable policies',
               'Add each funder, journal or institutional policy.',
               'ListQuestion')
integration_question('q:policy', lst, 'Policy',
                     'Search FAIRsharing policies.', policies)

ch = chapter('ch:datasets', 'Datasets',
             'Standards and repositories for each dataset.')
lst = question('q:datasets', ch, 'Datasets', 'Add each dataset.',
               'ListQuestion')
question('q:dataset-name', lst, 'Name', None, 'ValueQuestion',
         valueType='StringQuestionValueType', validations=[])
integration_question(
    'q:standard', lst, 'Metadata standard',
    'Plain search: the standards of the chosen policies are marked.',
    standards)
integration_question(
    'q:standard-any', lst, 'Other standard',
    'Plain search, without the policies.', standards_all)
integration_question(
    'q:repository', lst, 'Repository',
    'Only the databases the chosen policies recommend.', databases)

bundle = {
    'id': KM_ID,
    'name': 'FAIRsharing Test',
    'version': VERSION,
    'metamodelVersion': METAMODEL_VERSION,
    'packages': [{
        'id': KM_ID,
        'name': 'FAIRsharing Test',
        'version': VERSION,
        'phase': 'ReleasedKnowledgeModelPackagePhase',
        'metamodelVersion': METAMODEL_VERSION,
        'description': 'Test KM for the FAIRsharing plugin.',
        'readme': '# FAIRsharing Test\n\nTests the FAIRsharing plugin: '
                  'policy search, policy-aware standards and repositories, '
                  'and the compliance project action.',
        'license': 'Apache-2.0',
        'language': 'en',
        'previousPackageId': None, 'previousPackageVersion': None,
        'forkOfPackageId': None, 'forkOfPackageVersion': None,
        'mergeCheckpointPackageId': None,
        'mergeCheckpointPackageVersion': None,
        'events': events,
        'nonEditable': False,
        'createdAt': CREATED_AT,
    }],
}

out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else \
    pathlib.Path(__file__).with_name(f'{KM_ID}_{VERSION}.km')
out.write_text(json.dumps(bundle, indent=2) + '\n', encoding='utf-8')
print(f'{out.name}: {len(events)} events')
