import { KnowledgeModelIntegrationEditorComponentProps } from '@ds-wizard/plugin-sdk/elements'
import { SelectField } from '@ds-wizard/plugin-sdk/ui/Field'
import { Stack } from '@ds-wizard/plugin-sdk/ui/Layout'

import {
    IntegrationSettingsData,
    IntegrationSettingsDataCodec,
    PolicyModeSchema,
    RegistrySchema,
} from '../data/integration-settings-data'
import { SettingsData } from '../data/settings-data'

const REGISTRIES = [
    { value: 'standard', label: 'Standards' },
    { value: 'database', label: 'Databases' },
    { value: 'policy', label: 'Policies' },
    { value: 'collection', label: 'Collections' },
]

const POLICY_MODES = [
    { value: 'none', label: 'Search all records' },
    { value: 'boost', label: 'Show records of the chosen policies first' },
    { value: 'only', label: 'Offer only records of the chosen policies' },
]

export function IntegrationEditor({
    pluginIntegrationSettings,
    onPluginIntegrationSettingsChange,
}: KnowledgeModelIntegrationEditorComponentProps<SettingsData, null, IntegrationSettingsData>) {
    const settings = pluginIntegrationSettings ?? IntegrationSettingsDataCodec.parseOrInit(null)
    const change = (patch: Partial<IntegrationSettingsData>) =>
        onPluginIntegrationSettingsChange({ ...settings, ...patch })

    return (
        <Stack>
            <SelectField
                label="FAIRsharing registry"
                value={settings.registry}
                options={REGISTRIES}
                onChange={(value) => change({ registry: RegistrySchema.parse(value) })}
            />
            <SelectField
                label="Chosen policies"
                value={settings.policyMode}
                options={POLICY_MODES}
                onChange={(value) => change({ policyMode: PolicyModeSchema.parse(value) })}
                hint="Policies are the FAIRsharing policies chosen anywhere in the project with this plugin."
            />
        </Stack>
    )
}
