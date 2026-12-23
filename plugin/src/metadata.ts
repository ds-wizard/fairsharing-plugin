import { PluginMetadata } from '@ds-wizard/plugin-sdk/types'

import pkg from '../package.json' with { type: 'json' }

export const pluginMetadata: PluginMetadata = {
    uuid: '2a5df1ea-5100-4fad-8973-672febbb27e6',
    name: 'FAIRsharing',
    description:
        'Answer with FAIRsharing standards, databases and policies; search follows the chosen policies, and a compliance check shows what they recommend.',
    version: pkg.version,
}
