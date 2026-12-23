import { PluginBuilder } from '@ds-wizard/plugin-sdk/core'
import { Plugin } from '@ds-wizard/plugin-sdk/types'

import { ComplianceAction } from './components/ComplianceAction'
import { IntegrationEditor } from './components/IntegrationEditor'
import { IntegrationQuestionnaire } from './components/IntegrationQuestionnaire'
import { IntegrationSettingsDataCodec } from './data/integration-settings-data'
import { pluginMetadata } from './metadata'

export default function (_settingsInput: unknown, _userSettingsInput: unknown): Plugin {
    return PluginBuilder.createWithNoSettings(pluginMetadata)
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
        .createPlugin()
}
