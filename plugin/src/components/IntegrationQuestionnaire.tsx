import { createIntegrationReply } from '@ds-wizard/plugin-sdk/data'
import { KnowledgeModelIntegrationQuestionnaireComponentProps } from '@ds-wizard/plugin-sdk/elements'
import { AsyncBlock } from '@ds-wizard/plugin-sdk/ui/AsyncBlock'
import { Badge } from '@ds-wizard/plugin-sdk/ui/Badge'
import { Button } from '@ds-wizard/plugin-sdk/ui/Button'
import { EmptyState } from '@ds-wizard/plugin-sdk/ui/EmptyState'
import { TextField } from '@ds-wizard/plugin-sdk/ui/Field'
import { Stack } from '@ds-wizard/plugin-sdk/ui/Layout'
import { Link } from '@ds-wizard/plugin-sdk/ui/Link'
import { List, ListItem } from '@ds-wizard/plugin-sdk/ui/ListItem'
import { useEffect, useState } from 'react'

import {
    IntegrationSettingsData,
    IntegrationSettingsDataCodec,
} from '../data/integration-settings-data'
import { SettingsData } from '../data/settings-data'
import { FairsharingRecord, recordTitle, recordUrl, searchRecords } from '../service'

const DEBOUNCE_MS = 300

function toReply(record: FairsharingRecord) {
    // source marks the reply as this plugin's, so the service finds chosen policies
    return createIntegrationReply(`[${recordTitle(record)}](${recordUrl(record)})`, {
        source: 'fairsharing',
        id: record.id,
        doi: record.doi ?? null,
        name: record.name,
        abbreviation: record.abbreviation ?? null,
        registry: record.registry ?? null,
        homepage: record.homepage ?? null,
    })
}

export function IntegrationQuestionnaire({
    project,
    settings: { encryptedKey },
    pluginIntegrationSettings,
    onReplyChange,
}: KnowledgeModelIntegrationQuestionnaireComponentProps<
    SettingsData,
    null,
    IntegrationSettingsData
>) {
    const integrationSettings =
        pluginIntegrationSettings ?? IntegrationSettingsDataCodec.parseOrInit(null)
    const { registry, policyMode } = integrationSettings
    const [q, setQ] = useState('')
    const [records, setRecords] = useState<FairsharingRecord[]>([])
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | undefined>()

    // in "only" mode an empty query lists every record of the chosen policies
    const active = q.trim() !== '' || policyMode === 'only'

    useEffect(() => {
        if (!project || !active) {
            setRecords([])
            return
        }
        let current = true
        const timer = setTimeout(() => {
            setLoading(true)
            setError(undefined)
            searchRecords(project.uuid, encryptedKey, { registry, policyMode }, q)
                .then((result) => current && setRecords(result))
                .catch(() => current && setError('FAIRsharing search is not available.'))
                .finally(() => current && setLoading(false))
        }, DEBOUNCE_MS)
        return () => {
            current = false
            clearTimeout(timer)
        }
    }, [project, encryptedKey, active, registry, policyMode, q])

    return (
        <Stack>
            <TextField
                label={`Search FAIRsharing ${registry} records`}
                type="search"
                value={q}
                onChange={setQ}
            />
            <AsyncBlock loading={loading} error={error}>
                {active && records.length === 0 ? (
                    <EmptyState
                        title="Nothing found"
                        description={
                            policyMode === 'only'
                                ? 'The chosen policies recommend no matching records.'
                                : 'Try another name or abbreviation.'
                        }
                    />
                ) : (
                    <List>
                        {records.map((record) => (
                            <ListItem
                                key={record.id}
                                title={
                                    <Link href={recordUrl(record)} external>
                                        {recordTitle(record)}
                                    </Link>
                                }
                                fragments={record.recommendedBy.map((policy) => (
                                    <Badge key={policy.id} tone="success">
                                        {policy.name ?? `Policy ${policy.id}`}
                                    </Badge>
                                ))}
                                description={record.description ?? undefined}
                                actions={
                                    <Button onClick={() => onReplyChange(toReply(record))}>
                                        Choose
                                    </Button>
                                }
                            />
                        ))}
                    </List>
                )}
            </AsyncBlock>
        </Stack>
    )
}
