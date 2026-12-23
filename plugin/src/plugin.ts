import { PluginBuilder } from '@ds-wizard/plugin-sdk/core'
import { Plugin } from '@ds-wizard/plugin-sdk/types'
import { makeNullCodec } from '@ds-wizard/plugin-sdk/utils'

import { ComplianceAction } from './components/ComplianceAction'
import { IntegrationEditor } from './components/IntegrationEditor'
import { IntegrationQuestionnaire } from './components/IntegrationQuestionnaire'
import { Settings } from './components/Settings'
import { IntegrationSettingsDataCodec } from './data/integration-settings-data'
import { SettingsDataCodec } from './data/settings-data'
import { pluginMetadata } from './metadata'

export default function (_settingsInput: unknown, _userSettingsInput: unknown): Plugin {
    return PluginBuilder.create(pluginMetadata, SettingsDataCodec, makeNullCodec())
        .addKnowledgeModelIntegration(
            'FAIRsharing',
            'fairsharing',
            IntegrationSettingsDataCodec,
            'x-fairsharing-integration-editor',
            IntegrationEditor,
            'x-fairsharing-integration-questionnaire',
            IntegrationQuestionnaire,
        )
        .addProjectAction(
            'FAIRsharing compliance',
            'x-fairsharing-compliance-action',
            ComplianceAction,
        )
        .addSettings('x-fairsharing-settings', Settings)
        .createPlugin()
}
