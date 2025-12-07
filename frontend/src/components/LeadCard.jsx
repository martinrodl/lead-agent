import { useState } from 'react'
import { Badge, Button, Card, Flex, Text } from '@radix-ui/themes'
import { Copy, Phone, Mail, ExternalLink } from 'lucide-react'

const LeadCard = ({ lead }) => {
  const [copied, setCopied] = useState(false)

  const getScoreColor = (score) => {
    if (score >= 80) return 'green'
    if (score >= 50) return 'orange'
    return 'gray'
  }

  const copyToClipboard = async () => {
    const text = `LEAD: ${lead.name} (${lead.email})
SCORE: ${lead.score}/100
FIRMA: ${lead.company?.name || 'N/A'}
SUMMARY: ${lead.summary}
ACTION: ${lead.recommended_action}`

    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <Card className="hover:shadow-lg transition-all border-l-4"
          style={{ borderLeftColor: `var(--accent-${getScoreColor(lead.score)}-9)` }}>
      <Flex direction="column" gap="3">
        <Flex justify="between" align="center">
          <div>
            <Text size="2" weight="bold" className="text-lg">
              {lead.name}
            </Text>
            <Text size="1" color="gray">
              {lead.email} • {lead.timestamp ? lead.timestamp.slice(0,10) : ''}
            </Text>
          </div>

          <Badge color={getScoreColor(lead.score)} variant="solid">
            {lead.score}/100
          </Badge>
        </Flex>

        {lead.company && (
          <Flex direction="column" gap="1" className="bg-gray-50 p-3 rounded-lg">
            <Text size="2" weight="medium">💼 {lead.company.name}</Text>
            <Flex gap="2" wrap="wrap">
              {lead.company.revenue && (
                <Badge size="1" color="green">~{lead.company.revenue} CZK</Badge>
              )}
              {lead.company.employees && (
                <Badge size="1" color="blue">{lead.company.employees} zam.</Badge>
              )}
              {lead.company.tech_stack?.map((tech, i) => (
                <Badge key={i} size="1" color="purple">{tech}</Badge>
              ))}
            </Flex>
          </Flex>
        )}

        <Text size="2" className="text-gray-11 line-clamp-3">
          📝 {lead.message ? lead.message.slice(0, 200) : ''}...
        </Text>

        <div className="border-t pt-3">
          <Text size="1" weight="medium" className="mb-2 block">
            🎯 Doporučení: {lead.recommended_action}
          </Text>

          <Flex gap="2">
            <Button size="1" variant="outline" onClick={copyToClipboard}>
              {copied ? '✅ Zkopírováno!' : '📋 Copy'} <Copy size={14} />
            </Button>

            <Button size="1" variant="outline" color="green">
              📞 Call <Phone size={14} />
            </Button>

            <Button size="1" variant="outline" color="blue">
              ✉️ Reply <Mail size={14} />
            </Button>

            {lead.company?.website && (
              <Button size="1" variant="ghost">
                🌐 Web <ExternalLink size={14} />
              </Button>
            )}
          </Flex>
        </div>
      </Flex>
    </Card>
  )
}

export default LeadCard
